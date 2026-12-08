#!/usr/bin/env python3
"""Exercise context preflight with pinned local weights and synthetic controls.

No comparison request, graph-tool invocation, or text-generation endpoint is used.
The owned runtime is stopped in finally; SIGINT/SIGTERM also enter cleanup.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener

from context_preflight import BUILD, MODEL, dump, now, preflight, sha


ROOT = Path(__file__).resolve().parent


def file_sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024*1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def controls():
    old_raw = (ROOT/'qwen-1_5b-cpu-01/request.json').read_bytes()
    old = json.loads(old_raw)
    historical = json.loads((ROOT/'qwen-1_5b-cpu-01/result.json').read_text())
    historical_count = historical['server_reported_usage']['prompt_tokens']
    require(historical_count == 41, 'Historical anchor changed')
    inside = deepcopy(old)
    inside['max_tokens'] = 2048-historical_count-1
    equality = deepcopy(old)
    equality['max_tokens'] = 2048-historical_count
    unicode_history = {
        'model': MODEL, 'temperature': 0, 'seed': 17, 'max_tokens': 300,
        'messages': [
            {'role': 'system', 'content': 'Synthetic transport check. Preserve literal text.'},
            {'role': 'user', 'content': 'Record: café, λ, 東京, 🧪.\r\nSecond line.'},
            {'role': 'assistant', 'content': 'Recorded the supplied text.'},
            {'role': 'user', 'content': 'Count this complete conversation, including its final assistant prefix.'},
        ],
    }
    long_prompt = {'model': MODEL, 'max_tokens': 400,
                   'messages': [{'role': 'user', 'content': 'sample '*2500}]}
    duplicate = ('{"model":"'+MODEL+'","messages":[{"role":"user","content":"Synthetic"}],'
                 '"max_tokens":300,"max_tokens":400}\n').encode()
    tools = deepcopy(old)
    tools['tools'] = []
    multimodal = deepcopy(old)
    multimodal['messages'][-1]['content'] = [{'type': 'text', 'text': 'Synthetic'}]
    boolean_cap = deepcopy(old)
    boolean_cap['max_tokens'] = True
    wrong_model = deepcopy(old)
    wrong_model['model'] = 'unverified-alias'
    return [
        ('historical-request', old_raw, 0, {'input_tokens': historical_count}),
        ('unicode-history', dump(unicode_history), 0, {}),
        ('one-token-headroom', dump(inside), 0, {'remaining_after_cap_and_headroom': 0}),
        ('exact-context-equality', dump(equality), 1,
         {'requested_budget_fits': True, 'fits_with_headroom': False, 'requested_total_tokens': 2048}),
        ('overlong-prompt', dump(long_prompt), 1, {'prompt_admissible': False}),
        ('duplicate-key', duplicate, 2, {}),
        ('unsupported-tools', dump(tools), 2, {}),
        ('typed-content', dump(multimodal), 2, {}),
        ('boolean-budget', dump(boolean_cap), 2, {}),
        ('wrong-model', dump(wrong_model), 2, {}),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', type=Path, required=True)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    server, model, out = args.server.resolve(), args.model.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    inputs = out/'inputs'
    inputs.mkdir()
    cases = controls()
    plan = []
    for name, raw, expected_exit, expected_fields in cases:
        (inputs/(name+'.raw')).write_bytes(raw)
        plan.append({'name': name, 'request_sha256': sha(raw), 'expected_exit': expected_exit,
                     'expected_fields': expected_fields})
    (out/'control-plan.json').write_bytes(dump(plan))
    result = {
        'schema': 'director-b-context-controls/1', 'started_at_utc': now(),
        'status': 'STARTING', 'driver_sha256': file_sha(Path(__file__)),
        'checker_sha256': file_sha(ROOT/'context_preflight.py'),
        'control_plan_sha256': file_sha(out/'control-plan.json'),
        'historical_request_sha256': file_sha(ROOT/'qwen-1_5b-cpu-01/request.json'),
        'historical_result_sha256': file_sha(ROOT/'qwen-1_5b-cpu-01/result.json'),
        'expected_build': BUILD, 'generation_requests_issued': 0,
        'comparison_requests_used': False, 'warmup_enabled': False,
        'scope': 'Tokenizer/template endpoint controls and checker-policy boundaries; no generation-boundary test.',
        'controls': [],
    }
    proc = None
    old_handlers = {}

    def interrupted(signum, frame):
        raise KeyboardInterrupt('Received signal '+str(signum))

    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            old_handlers[signum] = signal.signal(signum, interrupted)
        metadata_path = ROOT/'qwen-1_5b-hub-metadata.json'
        metadata = json.loads(metadata_path.read_text())
        weight = next(item for item in metadata['selected_files'] if item['rfilename'] == model.name)
        actual = file_sha(model)
        require(actual == weight['lfs']['sha256'] and model.stat().st_size == weight['size'],
                'Weight bytes do not match the pinned source metadata')
        result['weight'] = {'path': str(model), 'bytes': model.stat().st_size, 'sha256': actual,
                            'model_id': metadata['model_id'], 'revision': metadata['revision'],
                            'source_metadata_sha256': file_sha(metadata_path)}
        host_path = ROOT/'host-and-runtime.json'
        pinned_runtime = json.loads(host_path.read_text())['runtime_files']
        result['runtime_files'] = {}
        for name, expected in pinned_runtime.items():
            path = server.parent/name
            observed = {'bytes': path.stat().st_size, 'sha256': file_sha(path)}
            require(observed == expected, 'Runtime pin mismatch: '+name)
            result['runtime_files'][name] = observed
        require(server.name == 'llama-server', 'Unexpected server executable name')
        result['host_runtime_manifest_sha256'] = file_sha(host_path)
        affinity = sorted(os.sched_getaffinity(0))[:4]
        require(len(affinity) == 4, 'Four affinity positions required')
        os.sched_setaffinity(0, affinity)
        result['cpu_affinity'] = affinity
        with socket.socket() as reserved:
            reserved.bind(('127.0.0.1', 0))
            port = reserved.getsockname()[1]
        origin = f'http://127.0.0.1:{port}'
        command = [str(server), '-m', str(model), '--alias', MODEL, '-c', '2048',
                   '-t', '4', '-tb', '4', '-np', '1', '-ngl', '0',
                   '--host', '127.0.0.1', '--port', str(port),
                   '--cache-type-k', 'f16', '--cache-type-v', 'f16',
                   '--no-cache-prompt', '--no-context-shift', '--no-webui',
                   '--threads-http', '1', '--no-warmup']
        result['argv'] = command
        env = {key: value for key, value in os.environ.items()
               if not key.startswith('LLAMA_ARG_') and key not in ('LD_PRELOAD', 'LD_LIBRARY_PATH')}
        local_open = build_opener(ProxyHandler({})).open
        with (out/'server.stdout.txt').open('wb') as stdout, (out/'server.stderr.txt').open('wb') as stderr:
            proc = subprocess.Popen(command, cwd=server.parent, env=env,
                                    stdout=stdout, stderr=stderr, start_new_session=True)
            result['owned_pid'] = proc.pid
            deadline = time.monotonic()+45
            while time.monotonic() < deadline:
                require(proc.poll() is None, 'Owned server exited before readiness')
                try:
                    with local_open(origin+'/health', timeout=1) as reply:
                        raw = reply.read(4096)
                        if reply.status == 200:
                            (out/'health.response.raw').write_bytes(raw)
                            break
                except (HTTPError, URLError, TimeoutError):
                    pass
                time.sleep(0.1)
            else:
                raise TimeoutError('Owned server did not become ready in 45 seconds')
            for name, raw, expected_exit, expected_fields in cases:
                receipt, code = preflight(inputs/(name+'.raw'), out/name, origin, MODEL)
                require(code == expected_exit, name+': unexpected exit '+str(code))
                for field, expected in expected_fields.items():
                    require(receipt.get(field) == expected, name+': unexpected '+field)
                require(receipt['generation_requests_issued'] == 0, name+': generation must remain absent')
                require(len(receipt['http_calls']) == (0 if expected_exit == 2 else 4),
                        name+': unexpected HTTP call count')
                item = {'name': name, 'status': 'PASS', 'preflight_status': receipt['status'],
                        'exit_code': code, 'input_tokens': receipt.get('input_tokens'),
                        'receipt_sha256': file_sha(out/name/'receipt.json')}
                result['controls'].append(item)
                print(json.dumps(item), flush=True)
            result['status'] = 'CONTROLS_PASSED'
    except BaseException as exc:
        result.update(status='FAILED', error=type(exc).__name__+': '+str(exc))
    finally:
        # Protect cleanup from a repeated signal; only this launch's PID is touched.
        for signum in old_handlers:
            signal.signal(signum, signal.SIG_IGN)
        if proc is not None:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                    result['forced_kill'] = False
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=10)
                    result['forced_kill'] = True
            else:
                result['forced_kill'] = False
            result['server_exit_code'] = proc.returncode
            if proc.returncode != 0 or result['forced_kill']:
                result['status'] = 'FAILED'
                result.setdefault('error', 'Owned server did not stop cleanly')
        for signum, handler in old_handlers.items():
            signal.signal(signum, handler)
        result['finished_at_utc'] = now()
        (out/'result.json').write_bytes(dump(result))
    print(json.dumps({key: result.get(key) for key in ['status', 'server_exit_code', 'forced_kill', 'error']}), flush=True)
    return 0 if result['status'] == 'CONTROLS_PASSED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
