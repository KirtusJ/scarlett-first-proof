"""Repeat the frozen local comparison. Run from any directory with a new output path."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from time import monotonic
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "harness"))
from run import save, server

WEIGHT_HASH = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
COMMON = ("Give a complete rigorous proof of the following theorem. Return only the LaTeX body "
          "for an article with amsmath, amssymb and amsthm already loaded. Omit the preamble, "
          "document environment and Markdown fences. If unable to finish, identify the gap.\n\n")
REVIEW = {
    "ordinary": "Read the draft. Give concise feedback on how to improve its mathematical content, completeness and exposition.",
    "acr": "Choose the most consequential inference in the draft. Design and carry out a check that can distinguish a valid inference from an invalid one. State what was checked and what remains open."
}
REVISE = {
    "ordinary": "Revise the draft using the feedback and deliver your best final proof.",
    "acr": "Use the review evidence to retain or repair the argument. Resolve the decisive objection or explicitly acknowledge what remains unproved."
}
PREFIX = "\\documentclass{article}\n\\usepackage{amsmath,amssymb,amsthm}\n\\begin{document}\n"
SUFFIX = "\n\\end{document}\n"

def call(connection, out, stage, prompt, cap):
    url, token = connection
    body = dict(model="local-proof", messages=[dict(role="user", content=prompt)],
                temperature=0, seed=17, max_tokens=cap)
    save(out / (stage + "-request.json"), body)
    request = Request(url + "/v1/chat/completions", data=json.dumps(body).encode(),
                      headers={"Content-Type":"application/json", "Authorization":"Bearer "+token})
    start = monotonic()
    with urlopen(request, timeout=240) as r:
        response = json.load(r)
    seconds = round(monotonic() - start, 3)
    save(out / (stage + "-response.json"), response)
    choice, usage = response["choices"][0], response["usage"]
    return choice["message"]["content"], dict(stage=stage, cap=cap, seconds=seconds,
        finish=choice["finish_reason"], prompt=usage["prompt_tokens"], generated=usage["completion_tokens"],
        cached=usage.get("prompt_tokens_details", {}).get("cached_tokens"))

def experiment(executable, weights, directory):
    with weights.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != WEIGHT_HASH:
            raise ValueError("Unexpected weights")
    directory.mkdir(parents=True, exist_ok=False)
    problem = (HERE / "problem.tex").read_text(encoding="ascii").strip()
    for arm in ("one-shot", "ordinary", "acr"):
        out = directory / arm
        out.mkdir()
        stages = []
        # Start each arm with a fresh server. Each call has exactly one user message.
        with server(executable, weights, out) as connection:
            if arm == "one-shot":
                final, record = call(connection, out, "answer", COMMON + problem, 1200)
            else:
                draft, first = call(connection, out, "draft", COMMON + problem, 300)
                feedback, second = call(connection, out, "feedback",
                    problem + "\n\nDraft:\n" + draft + "\n\n" + REVIEW[arm], 250)
                stages.extend([first, second])
                final, record = call(connection, out, "answer", COMMON + problem + "\n\nDraft:\n" + draft
                    + "\n\nFeedback:\n" + feedback + "\n\n" + REVISE[arm], 650)
            stages.append(record)
        rendered = (PREFIX + final + SUFFIX).encode("utf-8")
        (out / "final.tex").write_bytes(rendered)
        save(out / "usage.json", dict(arm=arm, weights_sha256=WEIGHT_HASH, stages=stages,
                                      final_sha256=hashlib.sha256(rendered).hexdigest()))
        print(arm, stages, flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("server", "weights", "out"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    experiment(args.server.resolve(), args.weights.resolve(), args.out.resolve())
