#!/usr/bin/env python3
"""Count frozen E messages, then measure one separate synthetic long request.

The E messages are sent only to template/tokenizer endpoints. The sole generation
request contains a synthetic notes inventory, never a research problem or answer.
Full working bodies stay in --out; a later publication manifest can retain hashes
without republishing the third-party prompt/problem text.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import socket
import subprocess
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


ROOT = Path(__file__).resolve().parent
MODEL = 'qwen2.5-7b-instruct-q4_k_m'
BUILD = 'b13081-553923ee5'
CONTEXT = 16384
CAP = 4096
SYNTHETIC_CAP = 256
RENDERS_SHA = '6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885'


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def dump(value):
    return (json.dumps(value, ensure_ascii=False, indent=1, allow_nan=False)+'\n').encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_for(messages, cap):
    return {'model': MODEL, 'messages': messages, 'temperature': 0, 'seed': 17,
            'max_tokens': cap, 'stream': True, 'stream_options': {'include_usage': True}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', type=Path, required=True)
    parser.add_argument('--models-dir', type=Path, required=True)
    parser.add_argument('--renders', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--synthetic-deadline-seconds', type=int, choices=(600, 1200), default=1200)
    args = parser.parse_args()
    server, models, renders, out = (p.resolve() for p in
                                   (args.server, args.models_dir, args.renders, args.out))
    out.mkdir(parents=True, exist_ok=False)
    plan = {
        'schema': 'director-b-e-context-probe/1',
        'context_tokens': CONTEXT, 'e_generation_cap': CAP,
        'e_inference_requests': 0, 'synthetic_generation_requests_max': 1,
        'synthetic_generation_cap': SYNTHETIC_CAP,
        'synthetic_target': 'Prompt count at least the longest E prompt and at most 100 tokens longer.',
        'synthetic_deadline_seconds': args.synthetic_deadline_seconds, 'max_owned_rss_kib': 9*1024*1024,
        'cpu_threads': 4, 'parallel_slots': 1, 'batch': 512, 'ubatch': 128,
        'kv_cache': 'f16', 'context_shift': False, 'prompt_cache': False,
        'warmup': False, 'temperature': 0, 'seed': 17,
        'expected_renders_sha256': RENDERS_SHA,
        'acceptance': 'All ten E counts agree across endpoints and input+4096+1<=16384; synthetic response is retained with usage or failure; owned server stops.',
        'limitations': 'Synthetic capacity/resource observation only; not E inference, proof quality, a full output-cap test, or a whole-batch runtime guarantee.',
    }
    (out/'plan.json').write_bytes(dump(plan))
    result = {'schema': plan['schema'], 'status': 'STARTING', 'started_at_utc': now(),
              'driver_sha256': file_sha(Path(__file__)), 'plan_sha256': file_sha(out/'plan.json'),
              'e_generation_requests_issued': 0, 'synthetic_generation_requests_issued': 0,
              'preflights': [], 'synthetic_count_attempts': [], 'guards': []}
    proc = None
    watcher = None
    stop = threading.Event()
    state = {'phase': 'preparation', 'generation_deadline': None}
    samples = []
    chunks = []
    raw_stream = bytearray()
    text_parts = []
    previous_handlers = {}

    def interrupt(signum, frame):
        raise KeyboardInterrupt('Received signal '+str(signum))

    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous_handlers[signum] = signal.signal(signum, interrupt)
        require(file_sha(renders/'renders.json') == RENDERS_SHA, 'Frozen render receipt differs')
        render_receipt = json.loads((renders/'renders.json').read_bytes())
        (out/'renders.json').write_bytes((renders/'renders.json').read_bytes())
        identifiers = [f'prob-{n:03d}' for n in range(1, 11)]
        require(list(render_receipt['messages']) == identifiers, 'Expected ten fixed ordered problem IDs')
        requests = []
        for identifier in identifiers:
            path = renders/(identifier+'.json')
            require(file_sha(path) == render_receipt['messages'][identifier], 'Changed rendered message '+identifier)
            body = json.loads(path.read_bytes())
            require(set(body) == {'messages'} and len(body['messages']) == 1, 'Unexpected message construction')
            message = body['messages'][0]
            require(set(message) == {'role', 'content'} and message['role'] == 'user'
                    and isinstance(message['content'], str), 'Expected one unchanged user message')
            requests.append((identifier, request_for(body['messages'], CAP)))
        metadata_path = ROOT/'qwen-7b-hub-metadata.json'
        metadata = json.loads(metadata_path.read_bytes())
        weights = []
        for item in metadata['selected_files']:
            if item['rfilename'].endswith('.gguf'):
                path = models/item['rfilename']
                actual = file_sha(path)
                require(actual == item['lfs']['sha256'] and path.stat().st_size == item['size'], 'Weight pin mismatch')
                weights.append({'file': path.name, 'bytes': path.stat().st_size, 'sha256': actual})
        weights.sort(key=lambda item: item['file'])
        require(len(weights) == 2, 'Expected both pinned 7B split files')
        result.update(weights=weights, model_id=metadata['model_id'], model_revision=metadata['revision'],
                      metadata_sha256=file_sha(metadata_path))
        pinned_runtime = json.loads((ROOT/'host-and-runtime.json').read_bytes())['runtime_files']
        for name, expected in pinned_runtime.items():
            path = server.parent/name
            require(path.stat().st_size == expected['bytes'] and file_sha(path) == expected['sha256'],
                    'Runtime file pin mismatch: '+name)
        require(server.name == 'llama-server', 'Unexpected server name')
        result['runtime_files'] = pinned_runtime
        result['host_runtime_manifest_sha256'] = file_sha(ROOT/'host-and-runtime.json')
        (out/'host-meminfo-before.txt').write_bytes(Path('/proc/meminfo').read_bytes())
        affinity = sorted(os.sched_getaffinity(0))[:4]
        require(len(affinity) == 4, 'Four affinity positions required')
        os.sched_setaffinity(0, affinity)
        result['cpu_affinity'] = affinity
        with socket.socket() as reserved:
            reserved.bind(('127.0.0.1', 0))
            port = reserved.getsockname()[1]
        origin = f'http://127.0.0.1:{port}'
        opener = build_opener(ProxyHandler({}), NoRedirects())
        command = [str(server), '-m', str(models/weights[0]['file']), '--alias', MODEL,
                   '-c', str(CONTEXT), '-t', '4', '-tb', '4', '-np', '1', '-ngl', '0',
                   '-b', '512', '-ub', '128', '--host', '127.0.0.1', '--port', str(port),
                   '--cache-type-k', 'f16', '--cache-type-v', 'f16', '--no-cache-prompt',
                   '--no-context-shift', '--no-webui', '--threads-http', '1', '--no-warmup', '--perf']
        result['argv'] = command
        env = {k: v for k, v in os.environ.items()
               if not k.startswith('LLAMA_ARG_') and k not in ('LD_PRELOAD', 'LD_LIBRARY_PATH')}
        launch_time = time.monotonic()
        state['phase'] = 'startup'
        with (out/'server.stdout.txt').open('wb') as stdout, (out/'server.stderr.txt').open('wb') as stderr:
            proc = subprocess.Popen(command, cwd=server.parent, env=env,
                                    stdout=stdout, stderr=stderr, start_new_session=True)
            result['owned_pid'] = proc.pid

            def monitor():
                while not stop.wait(0.2):
                    try:
                        fields = {}
                        for line in Path(f'/proc/{proc.pid}/status').read_text().splitlines():
                            key, _, value = line.partition(':')
                            if key in ('VmRSS', 'VmHWM', 'VmSize', 'Threads'):
                                fields[key] = value.strip()
                        sample = {'elapsed_seconds': time.monotonic()-launch_time,
                                  'phase': state['phase'], **fields}
                        samples.append(sample)
                        reason = None
                        if int(fields.get('VmRSS', '0 kB').split()[0]) > plan['max_owned_rss_kib']:
                            reason = 'owned RSS exceeded research guard'
                        if state['generation_deadline'] and time.monotonic() > state['generation_deadline']:
                            reason = 'synthetic total request deadline exceeded'
                        if reason:
                            result['guards'].append({'reason': reason, 'sample': sample})
                            proc.terminate()
                            return
                    except (FileNotFoundError, ProcessLookupError):
                        return

            watcher = threading.Thread(target=monitor, daemon=True)
            watcher.start()
            while time.monotonic()-launch_time < 45:
                require(proc.poll() is None, 'Server exited before ready')
                try:
                    with opener.open(origin+'/health', timeout=1) as reply:
                        if reply.status == 200:
                            (out/'health.json').write_bytes(reply.read())
                            break
                except (HTTPError, URLError, TimeoutError):
                    pass
                time.sleep(0.1)
            else:
                raise TimeoutError('Server readiness exceeded 45 seconds')
            result['server_ready_seconds_after_hashes'] = time.monotonic()-launch_time
            with opener.open(origin+'/props', timeout=10) as reply:
                props_raw = reply.read()
            (out/'server-props.json').write_bytes(props_raw)
            props = json.loads(props_raw)
            require(props['build_info'] == BUILD and props['model_alias'] == MODEL
                    and props['default_generation_settings']['n_ctx'] == CONTEXT
                    and props['total_slots'] == 1, 'Runtime props differ from planned configuration')
            result['props_sha256'] = sha(props_raw)
            result['chat_template_sha256'] = sha(props['chat_template'].encode())
            state['phase'] = 'counting'

            def count_body(name, body):
                folder = out/name
                folder.mkdir()
                original = dump(body)
                (folder/'request.json').write_bytes(original)
                http_calls = []

                def post(label, endpoint, payload):
                    require(endpoint in ('/apply-template', '/v1/chat/completions/input_tokens', '/tokenize'),
                            'Counting endpoint must not generate')
                    req = Request(origin+endpoint, payload, {'Content-Type': 'application/json'}, method='POST')
                    with opener.open(req, timeout=20) as response:
                        data = response.read(8388609)
                        require(response.status == 200 and len(data) <= 8388608, 'Counting response failed')
                    (folder/(label+'.request.json')).write_bytes(payload)
                    (folder/(label+'.response.json')).write_bytes(data)
                    http_calls.append({'endpoint': endpoint, 'status': 200, 'request_sha256': sha(payload),
                                       'response_sha256': sha(data)})
                    return json.loads(data)

                rendered = post('apply-template', '/apply-template', original)['prompt']
                require(isinstance(rendered, str) and rendered, 'Rendered prompt missing')
                (folder/'rendered-prompt.txt').write_bytes(rendered.encode())
                counted = post('input-tokens', '/v1/chat/completions/input_tokens', original)
                tokenized = post('tokenize', '/tokenize', dump({'content': rendered, 'add_special': True,
                                                              'parse_special': True, 'with_pieces': False}))
                tokens = tokenized['tokens']
                n = counted['input_tokens']
                require(type(n) is int and n > 0 and isinstance(tokens, list)
                        and all(type(t) is int and t >= 0 for t in tokens) and len(tokens) == n
                        and counted['object'] == 'response.input_tokens', 'Token paths disagree')
                row = {'name': name, 'request_sha256': sha(original), 'request_bytes': len(original),
                       'rendered_prompt_sha256': sha(rendered.encode()), 'rendered_prompt_bytes': len(rendered.encode()),
                       'input_tokens': n, 'token_array_count': len(tokens), 'max_tokens': body['max_tokens'],
                       'context': CONTEXT, 'headroom_tokens': 1,
                       'remaining_after_output_and_headroom': CONTEXT-n-body['max_tokens']-1,
                       'fits': n+body['max_tokens']+1 <= CONTEXT, 'http_calls': http_calls,
                       'observed_at_utc': now()}
                (folder/'count.json').write_bytes(dump(row))
                return row

            for identifier, body in requests:
                row = count_body(identifier, body)
                row['render_message_file_sha256'] = render_receipt['messages'][identifier]
                result['preflights'].append(row)
                print(json.dumps({k: row[k] for k in ('name', 'input_tokens', 'max_tokens', 'fits')}), flush=True)
                require(row['fits'], identifier+': proposed E budget does not fit')
            longest = max(row['input_tokens'] for row in result['preflights'])
            result['longest_e_prompt_tokens'] = longest
            target = longest+32
            lines = max(1, math.ceil(target/18))
            for attempt in range(1, 9):
                inventory = ''.join(f'Entry {number:06d}: fictional archive label for numbered notes.\n'
                                    for number in range(1, lines+1))
                content = ('This is a synthetic archive inventory for a resource measurement.\n'+inventory+
                           '\nExplain a simple method for organizing this collection in four short paragraphs. '
                           'Do not repeat the inventory.')
                synthetic_body = request_for([{'role': 'user', 'content': content}], SYNTHETIC_CAP)
                row = count_body('synthetic-count-'+str(attempt), synthetic_body)
                result['synthetic_count_attempts'].append(row)
                if longest <= row['input_tokens'] <= longest+100 and row['fits']:
                    break
                adjustment = math.ceil((target-row['input_tokens'])/max(1, row['input_tokens']/lines))
                lines = max(1, lines+(adjustment if adjustment else 1))
            else:
                raise ValueError('Could not build bounded synthetic long prompt; no generation issued')
            generation_raw = dump(synthetic_body)
            (out/'synthetic-request.json').write_bytes(generation_raw)
            result['synthetic_request_sha256'] = sha(generation_raw)
            result['synthetic_input_tokens_before_generation'] = row['input_tokens']
            state['phase'] = 'synthetic-generation'
            request_start = time.monotonic()
            state['generation_deadline'] = request_start+plan['synthetic_deadline_seconds']
            result['synthetic_generation_requests_issued'] = 1
            req = Request(origin+'/v1/chat/completions', generation_raw,
                          {'Content-Type': 'application/json'}, method='POST')
            first_text = None
            with opener.open(req, timeout=plan['synthetic_deadline_seconds']+5) as response:
                result['synthetic_http_status'] = response.status
                require(response.status == 200, 'Synthetic generation HTTP status')
                for line in response:
                    raw_stream.extend(line)
                    if not line.startswith(b'data: '):
                        continue
                    if line[6:].strip() == b'[DONE]':
                        result['stream_done'] = True
                        break
                    chunk = json.loads(line[6:])
                    chunks.append(chunk)
                    for choice in chunk.get('choices', []):
                        text = choice.get('delta', {}).get('content')
                        if text:
                            if first_text is None:
                                first_text = time.monotonic()-request_start
                            text_parts.append(text)
                        if choice.get('finish_reason'):
                            result['finish_reason'] = choice['finish_reason']
                    if chunk.get('usage') is not None:
                        result['server_reported_usage'] = chunk['usage']
                    if chunk.get('timings') is not None:
                        result['server_reported_timings'] = chunk['timings']
            state['generation_deadline'] = None
            result['synthetic_request_wall_seconds'] = time.monotonic()-request_start
            result['first_content_delta_seconds'] = first_text
            usage = result.get('server_reported_usage', {})
            require(result.get('stream_done') and usage.get('prompt_tokens') == row['input_tokens']
                    and type(usage.get('completion_tokens')) is int
                    and 0 < usage['completion_tokens'] <= SYNTHETIC_CAP,
                    'Synthetic usage/stream does not satisfy the planned observation')
            require(not result['guards'], 'A resource/deadline guard fired')
            result['status'] = 'OBSERVED'
    except BaseException as exc:
        result.update(status='FAILED', error=type(exc).__name__+': '+str(exc))
    finally:
        state['phase'] = 'shutdown'
        state['generation_deadline'] = None
        for signum in previous_handlers:
            signal.signal(signum, signal.SIG_IGN)
        if proc is not None:
            if proc.poll() is None:
                # The guard already sent termination; avoid a second interrupt.
                if not result['guards']:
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
        stop.set()
        if watcher is not None:
            watcher.join(timeout=2)
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)
        result['sampled_max_rss_kib'] = max((int(x['VmRSS'].split()[0]) for x in samples if 'VmRSS' in x), default=None)
        result['finished_at_utc'] = now()
        result['response_sse_sha256'] = sha(raw_stream)
        (out/'synthetic-response.sse').write_bytes(raw_stream)
        (out/'synthetic-response-chunks.json').write_bytes(dump(chunks))
        (out/'synthetic-answer.txt').write_text(''.join(text_parts), encoding='utf-8')
        (out/'process-samples.json').write_bytes(dump(samples))
        (out/'result.json').write_bytes(dump(result))
    print(json.dumps({key: result.get(key) for key in ('status', 'longest_e_prompt_tokens',
          'server_reported_usage', 'synthetic_request_wall_seconds', 'sampled_max_rss_kib',
          'server_exit_code', 'forced_kill', 'error')}), flush=True)
    return 0 if result['status'] == 'OBSERVED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
