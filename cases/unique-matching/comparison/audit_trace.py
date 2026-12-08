"""Check the published comparison traces without loading model weights."""
import hashlib
import json
from pathlib import Path
import sys

from compare import COMMON, HERE, PREFIX, REVIEW, REVISE, SUFFIX, WEIGHT_HASH

def check(ok, message):
    if not ok:
        raise ValueError(message)

def audit(root):
    problem = (HERE / "problem.tex").read_text(encoding="ascii").strip()
    drafts = {}
    for arm in ("one-shot", "ordinary", "acr"):
        folder = root / arm
        def read(name):
            return json.loads((folder / name).read_text(encoding="utf-8"))
        meta = read("usage.json")
        check(meta["arm"] == arm and meta["weights_sha256"] == WEIGHT_HASH, "Arm or weights mismatch")
        plan = [("answer", 1200)] if arm == "one-shot" else [("draft",300),("feedback",250),("answer",650)]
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
            response = read(stage + "-response.json")
            choice, usage = response["choices"][0], response["usage"]
            check(response["system_fingerprint"] == "b13081-553923ee5", "Unexpected inference build")
            texts[stage] = choice["message"]["content"]
            metadata = (stage, cap, choice["finish_reason"], usage["prompt_tokens"],
                        usage["completion_tokens"],usage["prompt_tokens_details"]["cached_tokens"])
            check(tuple(summary[k] for k in ("stage","cap","finish","prompt","generated","cached"))
                  == metadata and usage["completion_tokens"] <= cap, "Usage or stop mismatch")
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
