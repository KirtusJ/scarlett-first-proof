"""Offline consistency check of B's two deposited feasibility observations.

This cannot authenticate historical execution or establish model quality.
"""
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit():
    for label in ['qwen-1_5b', 'qwen-7b']:
        folder = ROOT/(label+'-cpu-01')
        result = json.loads((folder/'result.json').read_text())
        metadata = json.loads((ROOT/(label+'-hub-metadata.json')).read_text())
        request = json.loads((folder/'request.json').read_text())
        props = json.loads((folder/'server-props.json').read_text())
        require(result['status'] == 'OBSERVED' and result['http_status'] == 200, label+': response status')
        require(result['server_exit_code'] == 0 and result['forced_kill'] is False, label+': clean server stop')
        for name, field in [('request.json', 'request_sha256'), ('probe-plan.json', 'plan_sha256'), ('response.sse', 'response_stream_sha256')]:
            require(digest(folder/name) == result[field], label+': '+name+' identity')
        require(digest(ROOT/'run_probe.py') == result['driver_sha256'], label+': driver identity')
        require(digest(ROOT/(label+'-hub-metadata.json')) == result['source_metadata_sha256'], label+': source metadata identity')
        require(result['model_revision'] == metadata['revision'] and result['model_id'] == metadata['model_id'], label+': model identity')
        selected = {x['rfilename']: x for x in metadata['selected_files'] if x['rfilename'].endswith('.gguf')}
        require(set(selected) == {x['file'] for x in result['weights']}, label+': weight inventory')
        for weight in result['weights']:
            expected = selected[weight['file']]
            require(weight['sha256'] == expected['lfs']['sha256'] and weight['bytes'] == expected['size'], label+': reported weight pin')
        chunks = []
        done = False
        for line in (folder/'response.sse').read_bytes().splitlines():
            if line.startswith(b'data: '):
                if line[6:].strip() == b'[DONE]':
                    done = True
                else:
                    chunks.append(json.loads(line[6:]))
        require(done and result['stream_done'], label+': complete stream')
        require(chunks == json.loads((folder/'response-chunks.json').read_text()), label+': decoded stream')
        usage = next(x['usage'] for x in reversed(chunks) if x.get('usage') is not None)
        require(usage == result['server_reported_usage'], label+': recorded usage')
        require(usage['prompt_tokens']+usage['completion_tokens'] == usage['total_tokens'], label+': usage arithmetic')
        require(0 < usage['completion_tokens'] <= request['max_tokens'] == 128, label+': configured generation cap')
        require(props['default_generation_settings']['n_ctx'] == 2048 and props['total_slots'] == 1, label+': context/slots')
        require(0 <= result['first_content_delta_seconds'] <= result['request_wall_seconds'], label+': latency ordering')
        text = ''.join(c.get('delta', {}).get('content') or '' for row in chunks for c in row.get('choices', []))
        require(text == (folder/'answer.txt').read_text(), label+': untouched text reconstruction')
        samples = json.loads((folder/'process-samples.json').read_text())
        peak = max(int(x['VmRSS'].split()[0]) for x in samples if 'VmRSS' in x)
        require(peak == result['sampled_max_rss_kib'], label+': sampled RSS arithmetic')
        require(result['model_quality'] == 'NOT_ASSESSED' and result['sample_count'] == 1, label+': scope labels')
        print(label+': PASS — artifact bindings, stream/usage, configured cap/context, latency ordering, sampled RSS and stopped server receipt')
    print('Offline consistency only; no independent authentication, retokenization, latency reproduction or model-quality assessment.')


if __name__ == '__main__':
    audit()
