#!/usr/bin/env python3
"""Run one isolated local feasibility observation; never evaluate a proof here."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import socket
import subprocess
import threading
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, ProxyHandler, build_opener


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', type=Path, required=True)
    parser.add_argument('--models-dir', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--label', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.server = args.server.resolve()
    args.models_dir = args.models_dir.resolve()
    args.metadata = args.metadata.resolve()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    plan_path = Path(__file__).with_name('probe-plan.json')
    plan = json.loads(plan_path.read_text())
    metadata = json.loads(args.metadata.read_text())
    weights = []
    for item in metadata['selected_files']:
        if item['rfilename'].endswith('.gguf'):
            path = args.models_dir/item['rfilename']
            actual = file_sha(path)
            if actual != item['lfs']['sha256'] or path.stat().st_size != item['size']:
                raise ValueError('Weight identity mismatch: '+str(path))
            weights.append({'file': path.name, 'sha256': actual, 'bytes': path.stat().st_size})
    if not weights:
        raise ValueError('No selected weights')
    weights.sort(key=lambda x: x['file'])
    (args.out/'probe-plan.json').write_bytes(plan_path.read_bytes())
    available = sorted(os.sched_getaffinity(0))
    affinity = available[:plan['cpu_threads']]
    if len(affinity) != plan['cpu_threads']:
        raise RuntimeError('Four CPU affinity positions are required by this plan')
    os.sched_setaffinity(0, affinity)
    with socket.socket() as reserved:
        reserved.bind(('127.0.0.1', 0))
        port = reserved.getsockname()[1]
    base_url = f'http://127.0.0.1:{port}'
    local_open = build_opener(ProxyHandler({})).open
    command = [str(args.server), '-m', str(args.models_dir/weights[0]['file']),
               '--alias', args.label, '-c', '2048', '-t', '4', '-tb', '4',
               '-np', '1', '-ngl', '0', '--host', '127.0.0.1', '--port', str(port),
               '--cache-type-k', 'f16', '--cache-type-v', 'f16',
               '--no-cache-prompt', '--no-context-shift', '--no-webui',
               '--threads-http', '1', '--perf']
    request_body = {'model': args.label, 'messages': plan['messages'],
                    'temperature': 0, 'seed': 17, 'max_tokens': 128,
                    'stream': True, 'stream_options': {'include_usage': True}}
    request_bytes = (json.dumps(request_body, ensure_ascii=False, separators=(',', ':'))+'\n').encode()
    (args.out/'request.json').write_bytes(request_bytes)
    result = {'schema': plan['schema'], 'model_id': metadata['model_id'],
              'model_revision': metadata['revision'], 'weights': weights,
              'server_binary_sha256': file_sha(args.server),
              'argv': command, 'cpu_affinity': affinity,
              'source_metadata_sha256': file_sha(args.metadata),
              'plan_sha256': file_sha(plan_path),
              'driver_sha256': file_sha(Path(__file__)),
              'request_sha256': sha(request_bytes),
              'started_at_utc': datetime.now(timezone.utc).isoformat(),
              'status': 'STARTING', 'model_quality': 'NOT_ASSESSED',
              'cold_cache_claim': False, 'sample_count': 1}
    samples = []
    stop = threading.Event()
    proc = None
    start = time.monotonic()
    raw = bytearray()
    decoded = []
    output_text = []
    try:
        env = {k: v for k, v in os.environ.items() if not k.startswith('LLAMA_ARG_')}
        with (args.out/'server.stdout.txt').open('wb') as stdout, (args.out/'server.stderr.txt').open('wb') as stderr:
            proc = subprocess.Popen(command, cwd=args.server.parent, env=env,
                                    stdout=stdout, stderr=stderr, start_new_session=True)
            result['owned_pid'] = proc.pid

            def monitor():
                while not stop.wait(0.05):
                    try:
                        text = Path(f'/proc/{proc.pid}/status').read_text()
                        fields = {}
                        for line in text.splitlines():
                            key, _, value = line.partition(':')
                            if key in ['VmRSS', 'VmHWM', 'VmSize', 'Threads']:
                                fields[key] = value.strip()
                        samples.append({'elapsed_seconds': time.monotonic()-start, **fields})
                    except (FileNotFoundError, ProcessLookupError):
                        return
            watcher = threading.Thread(target=monitor, daemon=True)
            watcher.start()
            deadline = start + 180
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f'Server exited before ready: {proc.returncode}')
                try:
                    with local_open(base_url+'/health', timeout=1) as reply:
                        health = reply.read()
                        if reply.status == 200:
                            (args.out/'health.json').write_bytes(health)
                            break
                except (HTTPError, URLError, TimeoutError):
                    pass
                time.sleep(0.1)
            else:
                raise TimeoutError('Server did not become ready within 180 seconds')
            result['server_ready_seconds'] = time.monotonic()-start
            with local_open(base_url+'/props', timeout=10) as reply:
                (args.out/'server-props.json').write_bytes(reply.read())
            request_start = time.monotonic()
            first_content = None
            req = Request(base_url+'/v1/chat/completions', request_bytes,
                          headers={'Content-Type': 'application/json'}, method='POST')
            with local_open(req, timeout=90) as reply:
                result['http_status'] = reply.status
                for line in reply:
                    raw.extend(line)
                    if not line.startswith(b'data: '):
                        continue
                    data = line[6:].strip()
                    if data == b'[DONE]':
                        result['stream_done'] = True
                        break
                    chunk = json.loads(data)
                    decoded.append(chunk)
                    for choice in chunk.get('choices', []):
                        content = choice.get('delta', {}).get('content')
                        if content:
                            if first_content is None:
                                first_content = time.monotonic()-request_start
                            output_text.append(content)
                        if choice.get('finish_reason'):
                            result['finish_reason'] = choice['finish_reason']
                    if chunk.get('usage') is not None:
                        result['server_reported_usage'] = chunk['usage']
                    if chunk.get('timings') is not None:
                        result['server_reported_timings'] = chunk['timings']
            result['request_wall_seconds'] = time.monotonic()-request_start
            result['first_content_delta_seconds'] = first_content
            result['response_stream_sha256'] = sha(raw)
            result['status'] = 'OBSERVED' if result.get('stream_done') else 'INCOMPLETE_STREAM'
    except Exception as exc:
        result['status'] = 'FAILED'
        result['error'] = f'{type(exc).__name__}: {exc}'
    finally:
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
            result['server_exit_code'] = proc.returncode
        stop.set()
        if 'watcher' in locals():
            watcher.join(timeout=2)
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        result['child_process_resource_usage'] = {
            'kernel_max_rss_kib': usage.ru_maxrss,
            'user_cpu_seconds': usage.ru_utime,
            'system_cpu_seconds': usage.ru_stime,
            'scope': 'Owned server over startup, request and shutdown, including its default warmup; Linux ru_maxrss units KiB.'}
        result['sampled_max_rss_kib'] = max([int(x['VmRSS'].split()[0]) for x in samples if 'VmRSS' in x] or [0])
        result['process_sampling_interval_seconds'] = 0.05
        result['total_observation_wall_seconds'] = time.monotonic()-start
        result['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
        result['limits'] = plan['limitations'] + ['Usage/timings are reported by the pinned runtime; not an independent retokenization.', 'Readiness includes runtime default warmup and polling; not a controlled cold-storage benchmark.', 'First content delta measures client-visible text arrival, not model-internal first-token time.']
        (args.out/'response.sse').write_bytes(raw)
        (args.out/'response-chunks.json').write_text(json.dumps(decoded, indent=2)+'\n')
        (args.out/'answer.txt').write_text(''.join(output_text))
        (args.out/'process-samples.json').write_text(json.dumps(samples, indent=2)+'\n')
        (args.out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({key: result.get(key) for key in ['status', 'model_id', 'server_ready_seconds', 'request_wall_seconds', 'first_content_delta_seconds', 'server_reported_usage', 'finish_reason', 'sampled_max_rss_kib', 'server_exit_code', 'error']}, indent=2), flush=True)
    if result['status'] != 'OBSERVED':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
