"""Replay the exact E renderer and its controls, then independently bind output bytes.

No model is invoked. Actual problem and prompt text stay in a temporary snapshot;
the public report records identities, lengths and comparisons.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

PIN = "e119fe4b8d758c1762a5c9ee4a145761bf69b4c1"
UPSTREAM = "5908aab1a1067d0e858294950537d0c471d7bb7f"
BASE = "experiments/e-batch3/"
RECEIPT_SHA = "6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(repo, commit, path):
    return subprocess.check_output(["git","-C",str(repo),"show",commit+":"+path])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--prompt",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    sources = {path:blob(args.repo,PIN,path) for path in
               [BASE+"render.py",BASE+"protocol.json",BASE+"nonclaim.tex","tests/test_e_render.py"]}
    protocol = json.loads(sources[BASE+"protocol.json"])
    prompt = args.prompt.read_bytes()
    if sha(prompt) != protocol["prompt"]["file_sha256"]:
        raise ValueError("Prompt bytes differ from the pinned protocol")
    normalized = prompt.decode("utf-8").replace("\r\n","\n")
    title, blank, template = normalized.split("\n",2)
    if title!="OpenAI prompt for System C" or blank!="" or template.count("[Question]")!=1:
        raise ValueError("Unsupported prompt layout")
    prefix,suffix = template.split("[Question]")
    problems = [dict(id=f"prob-{i:03d}",latex=blob(args.source,UPSTREAM,
                f"batch-3-problems/problem-{i:02d}/problem.tex").decode("utf-8")) for i in range(1,11)]
    input_bytes = json.dumps(dict(problems=problems),ensure_ascii=False,indent=1).encode("utf-8")
    if sha(input_bytes)!=protocol["input_sha256"]:
        raise ValueError("Independent input differs from the pinned protocol")
    observations, executions = [], []
    with tempfile.TemporaryDirectory(prefix="director-d-e-render-") as temporary:
        root = Path(temporary)
        for path,raw in sources.items():
            target=root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        (root/"input.json").write_bytes(input_bytes)
        (root/"prompt.txt").write_bytes(prompt)
        output = root/"rendered"
        jobs=[
            ("renderer",[sys.executable,"-I","-B",str(root/BASE/"render.py"),"--input",str(root/"input.json"),
                         "--prompt",str(root/"prompt.txt"),"--out",str(output)],None),
            ("producer-controls",[sys.executable,"-I","-B",str(root/"tests/test_e_render.py")],
             dict(os.environ,E_INPUT=str(root/"input.json"),E_PROMPT=str(root/"prompt.txt")))
        ]
        for name,command,env in jobs:
            started,clock = datetime.now(timezone.utc).isoformat(),time.monotonic()
            process=subprocess.run(command,capture_output=True,env=env,timeout=30)
            elapsed=time.monotonic()-clock
            (args.out/(name+".stdout")).write_bytes(process.stdout)
            (args.out/(name+".stderr")).write_bytes(process.stderr)
            executions.append(dict(name=name,argv=[part.replace(str(root),"<snapshot>") for part in command],
                                   path_representation="Temporary snapshot prefix normalized",
                                   started_utc=started,elapsed_seconds=elapsed,exit=process.returncode,
                                   stdout_sha256=sha(process.stdout),stderr_sha256=sha(process.stderr)))
        receipt_bytes=(output/"renders.json").read_bytes()
        receipt=json.loads(receipt_bytes)
        (args.out/"producer-renders.json").write_bytes(receipt_bytes)
        for problem in problems:
            name=problem["id"]
            actual=(output/(name+".json")).read_bytes()
            content=prefix+problem["latex"]+suffix
            independent=(json.dumps(dict(messages=[dict(role="user",content=content)]),
                                    ensure_ascii=False,indent=1)+"\n").encode("utf-8")
            checks=dict(exact_message_bytes=actual==independent,
                        declared_message_hash=receipt["messages"][name]==sha(actual),
                        actual_message_schema=json.loads(actual)=={"messages":[{"role":"user","content":content}]})
            observations.append(dict(problem=name,request_bytes=len(actual),message_characters=len(content),
                                     message_utf8_bytes=len(content.encode("utf-8")),request_sha256=sha(actual),
                                     problem_utf8_sha256=sha(problem["latex"].encode("utf-8")),
                                     checks=checks,passed=all(checks.values())))
        clean_sources=all((root/path).read_bytes()==raw for path,raw in sources.items())
    checks=dict(all_executions_exit_zero=all(row["exit"]==0 for row in executions),
                exact_ten_messages=[row["problem"] for row in observations]==[f"prob-{i:03d}" for i in range(1,11)],
                independent_message_bytes=all(row["passed"] for row in observations),
                expected_renders_receipt=sha(receipt_bytes)==RECEIPT_SHA,
                prompt_template_digest=sha(template.encode("utf-8"))==protocol["prompt"]["template_sha256"],
                nonclaim_digest=sha(sources[BASE+"nonclaim.tex"])==protocol["nonclaim_sha256"],
                inspected_sources_unchanged=clean_sources)
    report=dict(schema="director-d-e-render-audit/1",protocol_commit=PIN,upstream_commit=UPSTREAM,
                script_sha256=sha(Path(__file__).read_bytes()),
                source_sha256={path:sha(raw) for path,raw in sources.items()},
                input_bytes=len(input_bytes),input_sha256=sha(input_bytes),
                prompt_bytes=len(prompt),prompt_file_sha256=sha(prompt),
                template_sha256=sha(template.encode("utf-8")),
                normalized_title_characters_removed=len(normalized)-len(template),
                title_characters=len(title),normalized_line_separators_removed=2,
                renders_sha256=sha(receipt_bytes),messages=observations,executions=executions,checks=checks,
                passed=all(checks.values()),new_model_inference_calls=0,e_outputs_opened=0,
                protocol_status=protocol["status"],
                context_tokens=protocol["model"]["context_tokens"],
                max_generated_tokens_per_problem=protocol["model"]["max_generated_tokens_per_problem"],
                scope="Exact renderer bytes and four producer controls; no context-fit, live transport, release-gate or grade claim")
    (args.out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({key:report[key] for key in ["passed","input_sha256","prompt_file_sha256","template_sha256",
          "renders_sha256","normalized_title_characters_removed","context_tokens","max_generated_tokens_per_problem",
          "new_model_inference_calls","e_outputs_opened"]},indent=2))
    return 0 if all(checks.values()) else 1


if __name__=="__main__":
    raise SystemExit(main())
