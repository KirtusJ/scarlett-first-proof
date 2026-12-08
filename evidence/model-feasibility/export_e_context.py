#!/usr/bin/env python3
"""Publish B's count metadata and synthetic probe, excluding E source bodies.

Raw third-party E requests/rendered text/token IDs remain in the working directory
and are bound by the manifest. Reproduce them from the pinned public input/render
sources; they are not necessary to republish for a count/resource report.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--working', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    working, out = args.working.resolve(), args.out.resolve()
    if working == out or working in out.parents or out in working.parents:
        raise SystemExit('Working and public directories must be separate')
    result = json.loads((working/'result.json').read_bytes())
    if result.get('status') not in ('OBSERVED', 'FAILED') or 'finished_at_utc' not in result:
        raise SystemExit('Only a finished observation may be exported')
    top_level = {
        'plan.json', 'renders.json', 'result.json', 'server-props.json', 'health.json',
        'server.stdout.txt', 'server.stderr.txt', 'host-meminfo-before.txt',
        'synthetic-request.json', 'synthetic-response.sse', 'synthetic-response-chunks.json',
        'synthetic-answer.txt', 'process-samples.json',
    }
    manifest = {'schema': 'director-b-e-working-artifact-manifest/1',
                'exporter_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'excluded_scope': 'E request/message bodies, template output text and token-ID arrays. They are rebuildable from pinned external problem/prompt sources and the published driver.',
                'files': {}}
    selected = []
    for path in sorted(working.rglob('*')):
        if not path.is_file():
            continue
        relative = path.relative_to(working)
        publish = ((len(relative.parts) == 1 and relative.name in top_level)
                   or (len(relative.parts) == 2 and relative.parts[0].startswith('synthetic-count-'))
                   or (len(relative.parts) == 2 and relative.parts[0].startswith('prob-')
                       and relative.name == 'count.json'))
        raw = path.read_bytes()
        manifest['files'][str(relative)] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                                          'published': publish}
        if publish:
            selected.append((path, relative))
    out.mkdir(parents=True, exist_ok=False)
    for source, relative in selected:
        target = out/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    (out/'working-artifact-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps({'published': len(selected), 'bound_working_files': len(manifest['files']),
                      'status': result['status']}))


if __name__ == '__main__':
    main()
