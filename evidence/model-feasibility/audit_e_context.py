#!/usr/bin/env python3
"""Check consistency of B's E count/resource deposit, including kept failures.

Without --working, E source bodies/token arrays are not available in the public
deposit: counts are checked as recorded metadata, not independently retokenized.
This auditor cannot authenticate historical execution or mathematical quality.
"""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(run, driver, working=None):
    result = json.loads((run/'result.json').read_bytes())
    plan = json.loads((run/'plan.json').read_bytes())
    manifest = json.loads((run/'working-artifact-manifest.json').read_bytes())
    require(result['driver_sha256'] == sha(driver), 'Executed driver snapshot differs')
    require(result['plan_sha256'] == sha(run/'plan.json'), 'Plan binding')
    require(result['props_sha256'] == sha(run/'server-props.json'), 'Server props binding')
    require(sha(run/'renders.json') == plan['expected_renders_sha256'], 'Frozen render receipt')
    require(result['e_generation_requests_issued'] == 0, 'E generation outside this probe scope')
    require(result['synthetic_generation_requests_issued'] <= 1, 'More than one synthetic request')
    props = json.loads((run/'server-props.json').read_bytes())
    require(props['build_info'] == 'b13081-553923ee5'
            and props['model_alias'] == 'qwen2.5-7b-instruct-q4_k_m'
            and props['total_slots'] == 1
            and props['default_generation_settings']['n_ctx'] == plan['context_tokens'], 'Pinned runtime props')
    for name, item in manifest['files'].items():
        relative = Path(name)
        require(not relative.is_absolute() and '..' not in relative.parts, 'Manifest path')
        if item['published']:
            path = run/relative
            require(path.is_file() and path.stat().st_size == item['bytes'] and sha(path) == item['sha256'],
                    'Published file binding: '+name)
        else:
            require(not (run/relative).exists(), 'An excluded E body is present in public export: '+name)
        if working:
            path = working/relative
            require(path.is_file() and path.stat().st_size == item['bytes'] and sha(path) == item['sha256'],
                    'Working file binding: '+name)
    rows = result['preflights']
    require([row['name'] for row in rows] == [f'prob-{n:03d}' for n in range(1, 11)], 'Ten ordered E counts')
    renders = json.loads((run/'renders.json').read_bytes())
    for row in rows:
        name = row['name']
        recorded = json.loads((run/name/'count.json').read_bytes())
        require({k: v for k, v in row.items() if k != 'render_message_file_sha256'} == recorded, 'Count summary binding')
        require(row['render_message_file_sha256'] == renders['messages'][name], 'Rendered message binding')
        n = row['input_tokens']
        require(type(n) is int and n > 0 and n == row['token_array_count'], 'Recorded count agreement')
        require(row['max_tokens'] == plan['e_generation_cap'] and row['context'] == plan['context_tokens'], 'Budget pins')
        require(row['fits'] and row['remaining_after_output_and_headroom'] == row['context']-n-row['max_tokens']-1
                and row['remaining_after_output_and_headroom'] >= 0, 'Conservative budget arithmetic')
        require([c['endpoint'] for c in row['http_calls']] ==
                ['/apply-template', '/v1/chat/completions/input_tokens', '/tokenize'], 'Count-only endpoint sequence')
        require(all(c['status'] == 200 for c in row['http_calls']), 'Count HTTP statuses')
        require(row['http_calls'][0]['request_sha256'] == row['request_sha256']
                == row['http_calls'][1]['request_sha256'], 'Unchanged original count bodies')
        if working:
            folder = working/name
            require(sha(folder/'request.json') == row['request_sha256'], 'Actual request identity')
            original = (folder/'request.json').read_bytes()
            require((folder/'apply-template.request.json').read_bytes() == original
                    == (folder/'input-tokens.request.json').read_bytes(), 'Exact raw count request reuse')
            rendered = json.loads((folder/'apply-template.response.json').read_bytes())['prompt']
            require(rendered.encode() == (folder/'rendered-prompt.txt').read_bytes(), 'Unnormalized rendered bytes')
            token_request = json.loads((folder/'tokenize.request.json').read_bytes())
            require(token_request == {'content': rendered, 'add_special': True,
                                      'parse_special': True, 'with_pieces': False}, 'Exact tokenization settings')
            require(len(json.loads((folder/'tokenize.response.json').read_bytes())['tokens']) == n
                    == json.loads((folder/'input-tokens.response.json').read_bytes())['input_tokens'], 'Actual retained counts')
    samples = json.loads((run/'process-samples.json').read_bytes())
    require(max(int(s['VmRSS'].split()[0]) for s in samples if 'VmRSS' in s)
            == result['sampled_max_rss_kib'], 'Sampled maximum RSS')
    stream = (run/'synthetic-response.sse').read_bytes()
    require(hashlib.sha256(stream).hexdigest() == result['response_sse_sha256'], 'Raw SSE binding')
    chunks = []
    done = False
    for line in stream.splitlines():
        if line.startswith(b'data: '):
            if line[6:].strip() == b'[DONE]':
                done = True
            else:
                chunks.append(json.loads(line[6:]))
    require(chunks == json.loads((run/'synthetic-response-chunks.json').read_bytes()), 'Decoded SSE chunks')
    content = ''.join(choice.get('delta', {}).get('content') or ''
                      for chunk in chunks for choice in chunk.get('choices', []))
    require(content.encode() == (run/'synthetic-answer.txt').read_bytes(), 'Answer reconstruction')
    if result['status'] == 'OBSERVED':
        usage = next(chunk['usage'] for chunk in reversed(chunks) if chunk.get('usage'))
        require(done and usage == result['server_reported_usage'], 'Completed usage receipt')
        require(usage['prompt_tokens'] == result['synthetic_input_tokens_before_generation'], 'Generation prompt count')
        require(0 < usage['completion_tokens'] <= plan['synthetic_generation_cap']
                and usage['total_tokens'] == usage['prompt_tokens']+usage['completion_tokens'], 'Synthetic budget/usage arithmetic')
        require(not result['guards'] and result['server_exit_code'] == 0 and not result['forced_kill'], 'Clean successful observation')
    else:
        require(result['status'] == 'FAILED' and result.get('error'), 'Explicit retained failure')
    print(json.dumps({'artifact_consistency': 'PASS', 'observation_status': result['status'],
                      'e_prompt_tokens': sum(r['input_tokens'] for r in rows),
                      'longest_e_prompt_tokens': max(r['input_tokens'] for r in rows),
                      'working_bodies_checked': working is not None,
                      'scope': 'Recorded bytes and arithmetic; no independent execution authentication or tokenization rerun.'}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--working', type=Path)
    args = parser.parse_args()
    audit(args.run.resolve(), args.driver.resolve(), args.working.resolve() if args.working else None)


if __name__ == '__main__':
    main()
