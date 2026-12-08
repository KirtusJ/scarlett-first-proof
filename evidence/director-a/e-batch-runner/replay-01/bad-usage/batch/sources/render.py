"""Render the exact E1 request messages for experiment E from a rehearsal input.

Usage (from the repository root):

    python3 -I experiments/e-batch3/render.py --input <input.json> --prompt <prompt file> --out <new dir>

--input is an input.json built by rehearsal/batch3/build_input.py. --prompt is First
Proof's one-shot prompt file, https://1stproof.org/assets/docs/openai-system-c-prompt.txt,
downloaded by the operator. Its text is not committed here; protocol.json pins its digest.

Fixed before the first run (protocol.json holds the values):

R1. Inputs. The prompt file's SHA-256 equals protocol["prompt"]["file_sha256"], and the
    input file's SHA-256 equals protocol["input_sha256"].
R2. Template. The prompt file is decoded as UTF-8 and its line endings are normalized to
    LF. The first line ("OpenAI prompt for System C") and the blank line that follows it
    are removed: they are the file's title, not part of the prompt. The resulting
    template contains the placeholder "[Question]" exactly once, and its SHA-256 equals
    protocol["prompt"]["template_sha256"].
R3. Rendering. For each problem, the user message is the template with "[Question]"
    replaced by the problem's "latex" string, unchanged. There is exactly one user
    message and no system message.
R4. No overwrite. --out must not exist. The script writes one <id>.json per problem,
    {"messages": [{"role": "user", "content": ...}]}, and renders.json with the digest of
    each written file.

This script performs no inference. Model, sampling and caps are fixed separately in
protocol.json by B before any run.
"""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACEHOLDER = "[Question]"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def template_from(prompt_bytes):
    lines = prompt_bytes.decode("utf-8").replace("\r\n", "\n").split("\n")
    if lines[0] != "OpenAI prompt for System C" or lines[1] != "":
        raise SystemExit("FAIL R2: unexpected title lines")
    template = "\n".join(lines[2:])
    if template.count(PLACEHOLDER) != 1:
        raise SystemExit("FAIL R2: placeholder count")
    return template


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--prompt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    protocol = json.loads((HERE / "protocol.json").read_text(encoding="utf-8"))

    prompt_bytes = args.prompt.read_bytes()
    input_bytes = args.input.read_bytes()
    if digest(prompt_bytes) != protocol["prompt"]["file_sha256"]:
        raise SystemExit("FAIL R1: prompt file digest")
    if digest(input_bytes) != protocol["input_sha256"]:
        raise SystemExit("FAIL R1: input digest")
    template = template_from(prompt_bytes)
    if digest(template.encode("utf-8")) != protocol["prompt"]["template_sha256"]:
        raise SystemExit("FAIL R2: template digest")
    if args.out.exists():
        raise SystemExit("FAIL R4: output directory exists")

    problems = json.loads(input_bytes)["problems"]
    args.out.mkdir(parents=True)
    written = {}
    for problem in problems:
        body = {"messages": [{"role": "user", "content": template.replace(PLACEHOLDER, problem["latex"])}]}
        data = (json.dumps(body, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        (args.out / f"{problem['id']}.json").write_bytes(data)
        written[problem["id"]] = digest(data)
    receipt = dict(input_sha256=digest(input_bytes), prompt_file_sha256=digest(prompt_bytes),
                   template_sha256=digest(template.encode("utf-8")), messages=written)
    (args.out / "renders.json").write_text(json.dumps(receipt, indent=1) + "\n", encoding="utf-8")
    print(f"PASS: {len(written)} E1 messages rendered from input {receipt['input_sha256']}")


if __name__ == "__main__":
    main()
