"""Check the published comparison traces without loading model weights."""
import hashlib
import json
import math
from pathlib import Path
import sys

from compare import COMMON, HERE, PREFIX, REVIEW, REVISE, SUFFIX, WEIGHT_HASH

PLANS = {"one-shot": (("answer", 1200),),
         "ordinary": (("draft", 300), ("feedback", 250), ("answer", 650)),
         "acr": (("draft", 300), ("feedback", 250), ("answer", 650))}

def check(ok, message):
    if not ok:
        raise ValueError(message)

def count(value, label):
    check(type(value) is int and value >= 0, label + ": expected nonnegative integer")
    return value

def audit(root):
    # Fresh producer runs also contain server.log. Inventory the call namespace,
    # preserving auxiliary files while refusing unindexed request/response pairs.
    expected = {arm + "/" + stage + suffix for arm, plan in PLANS.items()
                for stage, _ in plan for suffix in ("-request.json", "-response.json")}
    actual = {path.relative_to(root).as_posix()
              for pattern in ("*-request.json", "*-response.json")
              for path in root.rglob(pattern) if path.is_file()}
    check(actual == expected, "Request/response inventory mismatch: missing="
          + repr(sorted(expected - actual)) + " extra=" + repr(sorted(actual - expected)))
    problem = (HERE / "problem.tex").read_text(encoding="ascii").strip()
    drafts = {}
    for arm, plan in PLANS.items():
        folder = root / arm
        def read(name):
            return json.loads((folder / name).read_text(encoding="utf-8"))
        meta = read("usage.json")
        check(meta["arm"] == arm and meta["weights_sha256"] == WEIGHT_HASH, "Arm or weights mismatch")
        check(len(meta["stages"]) == len(plan), "Unexpected stage count")
        texts = {}
        for (stage, cap), summary in zip(plan, meta["stages"], strict=True):
            request = read(stage + "-request.json")
            prompt = COMMON + problem
            if stage == "feedback":
                prompt = problem + "\n\nDraft:\n" + texts["draft"] + "\n\n" + REVIEW[arm]
            elif stage == "answer" and arm != "one-shot":
                prompt += "\n\nDraft:\n" + texts["draft"] + "\n\nFeedback:\n" + texts["feedback"] + "\n\n" + REVISE[arm]
            check(request == dict(model="local-proof",messages=[dict(role="user",content=prompt)],
                                  temperature=0,seed=17,max_tokens=cap), "Unexpected request: "+arm+"/"+stage)
            check(type(request["temperature"]) in (int, float) and request["temperature"] == 0,
                  "Expected numeric zero temperature: " + arm + "/" + stage)
            response = read(stage + "-response.json")
            choice, usage = response["choices"][0], response["usage"]
            check(response["system_fingerprint"] == "b13081-553923ee5", "Unexpected inference build")
            texts[stage] = choice["message"]["content"]
            label = arm + "/" + stage
            prompt_tokens = count(usage["prompt_tokens"], label + ": prompt_tokens")
            generated = count(usage["completion_tokens"], label + ": completion_tokens")
            total = count(usage["total_tokens"], label + ": total_tokens")
            cached = count(usage["prompt_tokens_details"]["cached_tokens"], label + ": cached_tokens")
            check(total == prompt_tokens + generated,
                  "Token total mismatch: " + label)
            predicted = count(response["timings"]["predicted_n"], label + ": predicted_n")
            check(predicted == generated, "Generation counter mismatch: " + label)
            for key in ("cap", "prompt", "generated", "cached"):
                count(summary[key], label + ": summary." + key)
            seconds = summary["seconds"]
            check(type(seconds) in (int, float) and seconds >= 0
                  and (type(seconds) is int or math.isfinite(seconds)),
                  "Expected finite nonnegative HTTP seconds: " + label)
            metadata = (stage, cap, choice["finish_reason"], prompt_tokens, generated, cached)
            check(tuple(summary[k] for k in ("stage","cap","finish","prompt","generated","cached"))
                  == metadata and generated <= cap, "Usage or stop mismatch")
        proof = (PREFIX + texts["answer"] + SUFFIX).encode()
        check((folder/"final.tex").read_bytes()==proof and
              hashlib.sha256(proof).hexdigest()==meta["final_sha256"], "Final proof mismatch")
        if "draft" in texts:
            drafts[arm] = texts["draft"]
        print(arm, "prompt", sum(x["prompt"] for x in meta["stages"]),
              "generated",sum(x["generated"] for x in meta["stages"]),
              "HTTP seconds",round(sum(x["seconds"] for x in meta["stages"]),2))
    print("Revision arms received identical draft text:",drafts["ordinary"]==drafts["acr"])
    print("PASS: three arms, seven calls, budgets, handoffs, and final proof bytes")

if __name__ == "__main__":
    audit(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"evidence")
