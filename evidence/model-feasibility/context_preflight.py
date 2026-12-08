#!/usr/bin/env python3
"""Count a supported raw chat request without issuing a generation request.

This checks a pinned llama.cpp server's reported context and tokenization.
It does not attest the server's loaded weight bytes or predict output/latency.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


BUILD = 'b13081-553923ee5'
MODEL = 'qwen2.5-1.5b-instruct-q4_k_m'
MAX_REQUEST_BYTES = 262144
MAX_RESPONSE_BYTES = 8388608
HEADROOM = 1


class InputRejected(ValueError):
    """Request is invalid or outside this checker's deliberately small subset."""


class RuntimeRejected(RuntimeError):
    """Runtime identity, response, or independent count did not match."""


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key: '+key)
            result[key] = value
        return result

    def constant(value):
        raise ValueError('Non-finite JSON value: '+value)

    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant)


def integer(value):
    return type(value) is int


def validate_request(body, expected_model):
    if not isinstance(body, dict):
        raise InputRejected('Top-level JSON must be an object')
    required = {'model', 'messages', 'max_tokens'}
    optional = {'temperature', 'seed', 'stream', 'stream_options'}
    if not required <= body.keys() or body.keys() - required - optional:
        raise InputRejected('Required fields: model/messages/max_tokens; unsupported or missing top-level fields')
    if not isinstance(body['model'], str) or body['model'] != expected_model:
        raise InputRejected('Request model must equal the explicitly expected server alias')
    if not integer(body['max_tokens']) or not 1 <= body['max_tokens'] <= 2147483647:
        raise InputRejected('max_tokens must be a positive signed-32-bit integer, excluding booleans')
    messages = body['messages']
    if not isinstance(messages, list) or not 1 <= len(messages) <= 32:
        raise InputRejected('messages must contain 1 to 32 messages')
    expected_role = 'user'
    for index, message in enumerate(messages):
        if not isinstance(message, dict) or set(message) != {'role', 'content'}:
            raise InputRejected('Each message must contain only role and content')
        role, content = message['role'], message['content']
        if not isinstance(content, str):
            raise InputRejected('Only string message content is supported; no tools or media')
        try:
            content.encode('utf-8')
        except UnicodeError as exc:
            raise InputRejected('Message contains an unpaired Unicode surrogate') from exc
        if index == 0 and role == 'system':
            continue
        if role != expected_role:
            raise InputRejected('Conversation must alternate user/assistant after an optional initial system')
        expected_role = 'assistant' if role == 'user' else 'user'
    if messages[-1]['role'] != 'user':
        raise InputRejected('Conversation must end with user; assistant prefill is unsupported')
    if 'temperature' in body:
        value = body['temperature']
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 2:
            raise InputRejected('temperature must be a finite number in [0,2]')
    if 'seed' in body and (not integer(body['seed']) or not 0 <= body['seed'] <= 4294967295):
        raise InputRejected('seed must be an unsigned-32-bit integer, excluding booleans')
    if 'stream' in body and type(body['stream']) is not bool:
        raise InputRejected('stream must be a boolean')
    if 'stream_options' in body:
        options = body['stream_options']
        if (body.get('stream') is not True or not isinstance(options, dict)
                or set(options) != {'include_usage'} or type(options['include_usage']) is not bool):
            raise InputRejected('stream_options supports only boolean include_usage with stream=true')


def loopback_url(value):
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError as exc:
        raise InputRejected('Invalid server URL') from exc
    if (parts.scheme != 'http' or parts.hostname not in ('127.0.0.1', '::1')
            or parts.username is not None or parts.password is not None
            or parts.path not in ('', '/') or parts.query or parts.fragment
            or port is None):
        raise InputRejected('Use a literal loopback HTTP origin with an explicit port and no credentials/path')
    return value.rstrip('/')


def preflight(request_path, out, server_url, expected_model=MODEL, expected_context=2048,
              expected_build=BUILD):
    request_path, out = Path(request_path).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    receipt = {
        'schema': 'director-b-context-preflight/1',
        'started_at_utc': now(), 'status': 'STARTING',
        'checker_sha256': sha(Path(__file__).read_bytes()),
        'request_source': str(request_path),
        'expected_model_alias': expected_model, 'expected_context': expected_context,
        'expected_build': expected_build, 'operational_headroom_tokens': HEADROOM,
        'http_calls': [], 'generation_requests_issued': 0,
        'scope': 'Text-only request token count and budget arithmetic; no generation or proof evaluation.',
        'limitations': [
            'Server props and alias do not authenticate loaded weight or runtime file bytes; bind a separate launch receipt.',
            'One-token headroom is a source-derived policy for the pinned runtime with context shifting disabled.',
            'No claim of full output length, output correctness, elapsed time, or future request fit.',
        ],
    }
    exit_code = 3

    def http(label, method, endpoint, payload=None):
        allowed = {('GET', '/props'), ('POST', '/apply-template'),
                   ('POST', '/tokenize'), ('POST', '/v1/chat/completions/input_tokens')}
        if (method, endpoint) not in allowed:
            raise RuntimeRejected('Endpoint is not on the no-generation allowlist')
        prefix = f'{len(receipt["http_calls"])+1:02d}-{label}'
        entry = {'method': method, 'endpoint': endpoint, 'started_at_utc': now()}
        receipt['http_calls'].append(entry)
        if payload is not None:
            name = prefix+'.request.json'
            (out/name).write_bytes(payload)
            entry.update(request_file=name, request_sha256=sha(payload), request_bytes=len(payload))
        req = Request(origin+endpoint, data=payload,
                      headers={'Content-Type': 'application/json'} if payload is not None else {},
                      method=method)
        started = time.monotonic()
        try:
            try:
                response = opener.open(req, timeout=15)
            except HTTPError as exc:
                response = exc
            with response:
                entry['http_status'] = response.code
                raw = response.read(MAX_RESPONSE_BYTES+1)
                name = prefix+'.response.raw'
                (out/name).write_bytes(raw)
                complete = len(raw) <= MAX_RESPONSE_BYTES
                entry.update(response_file=name, response_sha256=sha(raw), response_bytes=len(raw),
                             response_complete=complete)
                if not complete:
                    raise RuntimeRejected('Response exceeds size limit; stored bytes are only a prefix')
                if response.code != 200:
                    raise RuntimeRejected(f'{endpoint} returned HTTP {response.code}')
            try:
                return strict_json(raw)
            except (ValueError, UnicodeError, RecursionError) as exc:
                raise RuntimeRejected('Invalid JSON response from '+endpoint) from exc
        except Exception as exc:
            entry['error'] = type(exc).__name__+': '+str(exc)[:1000]
            raise
        finally:
            entry['elapsed_seconds'] = time.monotonic()-started

    try:
        origin = loopback_url(server_url)
        receipt['server_origin'] = origin
        if not expected_model or expected_build != BUILD or expected_context != 2048:
            raise InputRejected('This version requires an explicit model alias, the pinned build, and context 2048')
        with request_path.open('rb') as source:
            raw = source.read(MAX_REQUEST_BYTES+1)
        receipt['request_bytes_read'] = len(raw)
        if len(raw) > MAX_REQUEST_BYTES:
            (out/'request.prefix.raw').write_bytes(raw)
            receipt.update(request_complete=False, request_prefix_sha256=sha(raw))
            raise InputRejected('Request exceeds 262144 bytes; preserved prefix is not a complete request')
        (out/'request.raw').write_bytes(raw)
        receipt.update(request_complete=True, request_sha256=sha(raw))
        try:
            body = strict_json(raw)
            validate_request(body, expected_model)
        except (ValueError, UnicodeError, RecursionError, OverflowError) as exc:
            raise InputRejected(str(exc)) from exc
        receipt['max_tokens'] = body['max_tokens']
        opener = build_opener(ProxyHandler({}), NoRedirects())
        props = http('props', 'GET', '/props')
        if not isinstance(props, dict):
            raise RuntimeRejected('props must be an object')
        settings = props.get('default_generation_settings', {})
        if not isinstance(settings, dict):
            raise RuntimeRejected('Missing generation settings')
        context = settings.get('n_ctx')
        if (not integer(context) or context != expected_context
                or props.get('build_info') != expected_build
                or props.get('model_alias') != expected_model
                or type(props.get('total_slots')) is not int or props['total_slots'] != 1
                or not isinstance(props.get('chat_template'), str) or not props['chat_template']):
            raise RuntimeRejected('Server build, context, model alias, one-slot configuration, or template mismatch')
        receipt['observed_server'] = {
            'build_info': props['build_info'], 'model_alias': props['model_alias'],
            'model_path': props.get('model_path'), 'context': context, 'total_slots': props['total_slots'],
            'chat_template_utf8_sha256': sha(props['chat_template'].encode('utf-8')),
        }
        rendered = http('apply-template', 'POST', '/apply-template', raw)
        if not isinstance(rendered, dict) or not isinstance(rendered.get('prompt'), str) or not rendered['prompt']:
            raise RuntimeRejected('Template endpoint did not return a nonempty string prompt')
        prompt = rendered['prompt'].encode('utf-8')
        (out/'rendered-prompt.txt').write_bytes(prompt)
        receipt.update(rendered_prompt_sha256=sha(prompt), rendered_prompt_bytes=len(prompt))
        counted = http('input-tokens', 'POST', '/v1/chat/completions/input_tokens', raw)
        token_request = dump({'content': rendered['prompt'], 'add_special': True,
                              'parse_special': True, 'with_pieces': False})
        tokenized = http('tokenize', 'POST', '/tokenize', token_request)
        tokens = tokenized.get('tokens') if isinstance(tokenized, dict) else None
        if (not isinstance(tokens, list) or not tokens
                or any(not integer(token) or token < 0 for token in tokens)):
            raise RuntimeRejected('Tokenizer did not return a nonempty integer-token array')
        count = counted.get('input_tokens') if isinstance(counted, dict) else None
        if (not integer(count) or count < 1 or counted.get('object') != 'response.input_tokens'
                or count != len(tokens)):
            raise RuntimeRejected('Dedicated input-token count and rendered-prompt tokenization disagree')
        cap = body['max_tokens']
        fits = count < context and count+cap+HEADROOM <= context
        receipt.update(
            input_tokens=count, independently_tokenized_prompt_tokens=len(tokens), counts_agree=True,
            prompt_admissible=count < context,
            requested_budget_fits=count+cap <= context,
            requested_total_tokens=count+cap,
            required_with_headroom=count+cap+HEADROOM,
            remaining_after_cap_and_headroom=context-count-cap-HEADROOM,
            fits_with_headroom=fits,
            status='FITS_WITH_ONE_TOKEN_HEADROOM' if fits else 'DOES_NOT_FIT_WITH_ONE_TOKEN_HEADROOM',
        )
        exit_code = 0 if fits else 1
    except InputRejected as exc:
        receipt.update(status='REJECTED_INPUT', error=str(exc))
        exit_code = 2
    except Exception as exc:
        receipt.update(status='RUNTIME_CHECK_FAILED', error=type(exc).__name__+': '+str(exc)[:1000])
        exit_code = 3
    finally:
        receipt.update(finished_at_utc=now(), exit_code=exit_code)
        (out/'receipt.json').write_bytes(dump(receipt))
    return receipt, exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server-url', required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True, help='New evidence directory; existing paths are refused')
    parser.add_argument('--expected-model', required=True)
    args = parser.parse_args()
    receipt, code = preflight(args.request, args.out, args.server_url, args.expected_model)
    print(json.dumps({key: receipt.get(key) for key in [
        'status', 'input_tokens', 'max_tokens', 'requested_budget_fits',
        'fits_with_headroom', 'remaining_after_cap_and_headroom', 'error',
    ]}, allow_nan=False))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
