"""Director D's independent offline audit of the frozen seven-call deposit.

Reads immutable Git blobs, imports no producer code, and performs no inference.
Time values use decimal strings. Passing means deposited-record consistency.
"""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess

PIN = "7453be60a3c38e43b75c3498638d4382cf05ab71"
BASE = "cases/unique-matching/comparison/"
WEIGHTS = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
FINGERPRINT = "b13081-553923ee5"
PLAN = {"one-shot": (("answer", 1200),),
        "ordinary": (("draft", 300), ("feedback", 250), ("answer", 650)),
        "acr": (("draft", 300), ("feedback", 250), ("answer", 650))}

# Independently transcribed from inspected source and the announced plan.
# Do not import the producer's functions or constants.
COMMON = ("Give a complete rigorous proof of the following theorem. Return only the LaTeX body "
          "for an article with amsmath, amssymb and amsthm already loaded. Omit the preamble, "
          "document environment and Markdown fences. If unable to finish, identify the gap.\n\n")
FEEDBACK = {
    "ordinary": "Read the draft. Give concise feedback on how to improve its mathematical content, completeness and exposition.",
    "acr": "Choose the most consequential inference in the draft. Design and carry out a check that can distinguish a valid inference from an invalid one. State what was checked and what remains open."
}
REVISION = {
    "ordinary": "Revise the draft using the feedback and deliver your best final proof.",
    "acr": "Use the review evidence to retain or repair the argument. Resolve the decisive objection or explicitly acknowledge what remains unproved."
}
PREFIX = "\\documentclass{article}\n\\usepackage{amsmath,amssymb,amsthm}\n\\begin{document}\n"
SUFFIX = "\n\\end{document}\n"


class AuditFailure(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise AuditFailure(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key: " + key)
            result[key] = value
        return result

    def invalid(value):
        raise AuditFailure("non-finite JSON value: " + value)

    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs,
                      parse_float=Decimal, parse_constant=invalid)


def integer(value, label):
    require(type(value) is int and value >= 0, label + ": expected nonnegative integer")
    return value


def duration(value, label):
    require(type(value) in (int, Decimal), label + ": expected numeric duration")
    value = Decimal(value)
    require(value.is_finite() and value >= 0, label + ": invalid duration")
    return value


def expected_prompt(arm, stage, problem, texts):
    if stage == "feedback":
        return problem + "\n\nDraft:\n" + texts["draft"] + "\n\n" + FEEDBACK[arm]
    prompt = COMMON + problem
    if stage == "answer" and arm != "one-shot":
        prompt += ("\n\nDraft:\n" + texts["draft"] + "\n\nFeedback:\n"
                   + texts["feedback"] + "\n\n" + REVISION[arm])
    return prompt


def audit(files):
    """Inspect a map of repository-relative paths to exact file bytes."""
    expected = set()
    for arm, stages in PLAN.items():
        folder = BASE + "evidence/" + arm + "/"
        expected.update(folder + name for name in ("usage.json", "final.tex"))
        for stage, _ in stages:
            expected.update(folder + stage + suffix for suffix in ("-request.json", "-response.json"))
    actual = {name for name in files if name.startswith(BASE + "evidence/")}
    require(actual == expected, "evidence inventory mismatch: missing="
            + repr(sorted(expected - actual)) + " extra=" + repr(sorted(actual - expected)))
    problem_bytes = files[BASE + "problem.tex"]
    problem = problem_bytes.decode("ascii").strip()
    arms, calls, response_ids, drafts, initial_prompts = [], [], [], {}, []
    for arm, stages in PLAN.items():
        folder = BASE + "evidence/" + arm + "/"
        meta = strict_json(files[folder + "usage.json"])
        require(meta["arm"] == arm and meta["weights_sha256"] == WEIGHTS,
                arm + ": recorded arm/weights identity mismatch")
        require(len(meta["stages"]) == len(stages), arm + ": stage count mismatch")
        texts, arm_calls = {}, []
        for (stage, cap), summary in zip(stages, meta["stages"], strict=True):
            label = arm + "/" + stage
            rp, sp = folder + stage + "-request.json", folder + stage + "-response.json"
            request, response = strict_json(files[rp]), strict_json(files[sp])
            prompt = expected_prompt(arm, stage, problem, texts)
            wanted = dict(model="local-proof", messages=[dict(role="user", content=prompt)],
                          temperature=0, seed=17, max_tokens=cap)
            require(request == wanted, label + ": exact request/handoff mismatch")
            require(type(request["max_tokens"]) is int and type(request["seed"]) is int,
                    label + ": noninteger cap or seed")
            require(type(request["temperature"]) in (int, Decimal) and request["temperature"] == 0,
                    label + ": expected numeric zero temperature")
            if stage == "draft" or arm == "one-shot":
                initial_prompts.append(prompt)
            require(response["model"] == "local-proof", label + ": response alias mismatch")
            require(response["system_fingerprint"] == FINGERPRINT, label + ": fingerprint mismatch")
            require(response["object"] == "chat.completion", label + ": response object mismatch")
            require(len(response["choices"]) == 1, label + ": ambiguous response choice")
            choice = response["choices"][0]
            require(type(choice["index"]) is int and choice["index"] == 0, label + ": choice index")
            require(choice["message"]["role"] == "assistant"
                    and isinstance(choice["message"]["content"], str), label + ": answer text")
            require(choice["finish_reason"] in ("length", "stop"), label + ": unexpected finish reason")
            texts[stage] = choice["message"]["content"]
            rid = response["id"]
            require(isinstance(rid, str) and rid and rid not in response_ids,
                    label + ": missing/duplicate response ID")
            response_ids.append(rid)
            integer(response["created"], label + ": created")
            usage, timing = response["usage"], response["timings"]
            p = integer(usage["prompt_tokens"], label + ": prompt_tokens")
            g = integer(usage["completion_tokens"], label + ": completion_tokens")
            total = integer(usage["total_tokens"], label + ": total_tokens")
            cache = integer(usage["prompt_tokens_details"]["cached_tokens"], label + ": cached_tokens")
            require(total == p + g, label + ": total_tokens differs from prompt+completion")
            require(cache <= p and g <= cap, label + ": cache or generation exceeds limit")
            for key in ("cap", "prompt", "generated", "cached"):
                integer(summary[key], label + ": summary." + key)
            require(tuple(summary[k] for k in ("stage", "cap", "finish", "prompt", "generated", "cached"))
                    == (stage, cap, choice["finish_reason"], p, g, cache), label + ": summary mismatch")
            cn = integer(timing["cache_n"], label + ": cache_n")
            pn = integer(timing["prompt_n"], label + ": prompt_n")
            gn = integer(timing["predicted_n"], label + ": predicted_n")
            require(cn == cache and cn + pn == p and gn == g,
                    label + ": timing/usage token counters disagree")
            client = duration(summary["seconds"], label + ": client seconds")
            pm = duration(timing["prompt_ms"], label + ": prompt_ms")
            gm = duration(timing["predicted_ms"], label + ": predicted_ms")
            server = (pm + gm) / Decimal(1000)
            require(client + Decimal("0.001") >= server,
                    label + ": client duration shorter than reported server work")
            require(p + cap <= 2048, label + ": prompt+cap exceeds declared context")
            row = dict(arm=arm, stage=stage, request=rp, response=sp,
                       request_sha256=sha(files[rp]), response_sha256=sha(files[sp]),
                       response_id=rid, response_created=response["created"],
                       requested_cap=cap, reported_prompt_tokens=p, reported_generated_tokens=g,
                       reported_total_tokens=total, reported_cached_prompt_tokens=cache,
                       reported_evaluated_prompt_tokens=pn, finish_reason=choice["finish_reason"],
                       generation_cap_reached=g == cap, requested_cap_unused=cap-g,
                       reported_prompt_plus_cap=p+cap, recorded_client_seconds=str(client),
                       reported_prompt_ms=str(pm), reported_generation_ms=str(gm),
                       reported_server_seconds=str(server), client_minus_server_seconds=str(client-server),
                       decoded_answer_utf8_bytes=len(texts[stage].encode("utf-8")),
                       decoded_answer_sha256=sha(texts[stage].encode("utf-8")),
                       exact_request_and_handoff_match=True)
            arm_calls.append(row)
            calls.append(row)
        final = (PREFIX + texts["answer"] + SUFFIX).encode("utf-8")
        require(files[folder + "final.tex"] == final, arm + ": final bytes differ from answer+wrapper")
        require(meta["final_sha256"] == sha(final), arm + ": final digest mismatch")
        if "draft" in texts:
            drafts[arm] = texts["draft"]
        result = dict(arm=arm, represented_calls=len(arm_calls), final_utf8_bytes=len(final),
                      final_sha256=sha(final), final_byte_match=True, final_digest_match=True)
        result["allocated_generation_cap"] = sum(x["requested_cap"] for x in arm_calls)
        for key in ("reported_prompt_tokens", "reported_generated_tokens", "reported_total_tokens",
                    "reported_cached_prompt_tokens", "reported_evaluated_prompt_tokens"):
            result[key] = sum(x[key] for x in arm_calls)
        for key in ("recorded_client_seconds", "reported_server_seconds"):
            result[key] = str(sum(Decimal(x[key]) for x in arm_calls))
        arms.append(result)
    require(len(set(initial_prompts)) == 1, "initial prompts differ")
    totals = {key: sum(a[key] for a in arms) for key in
              ("represented_calls", "allocated_generation_cap", "reported_prompt_tokens",
               "reported_generated_tokens", "reported_total_tokens", "reported_cached_prompt_tokens",
               "reported_evaluated_prompt_tokens")}
    for key in ("recorded_client_seconds", "reported_server_seconds"):
        totals[key] = str(sum(Decimal(a[key]) for a in arms))
    totals["finish_reasons"] = dict(Counter(c["finish_reason"] for c in calls))
    return dict(status="DEPOSIT_CONSISTENCY_CHECKS_PASSED", arms=arms, calls=calls, totals=totals,
                same_initial_prompt=True, revision_drafts_equal_observed=drafts["ordinary"] == drafts["acr"],
                draft_equality_is_an_observation_not_a_determinism_requirement=True,
                response_ids_unique_observed=True, problem_file_sha256=sha(problem_bytes),
                problem_transformation="ASCII decode and strip leading/trailing whitespace, as frozen in source",
                answer_transformation="Decode deposited JSON message.content; place unchanged content between fixed UTF-8 wrapper",
                fresh_inference_ran=False, historical_execution_authenticated=False,
                proof_correctness_assessed=False,
                missing_observables=[
                    "Original HTTP response bytes/headers: producer parses JSON and reserializes it.",
                    "Server logs, complete historical process command/environment, executable digest and independently observed weight-file digest.",
                    "Independent tokenizer replay and effective server context/cache configuration.",
                    "A complete call ledger proving no unrecorded attempts, retries or external interaction.",
                    "Full experiment start/end receipts, startup/shutdown and weight-hashing durations.",
                    "Process CPU time, CPU cycles, energy, money spent and total compute."
                ],
                interpretation="Equal requested generation ceilings; unequal observed token usage and recorded request durations. No equal-total-compute or general model-performance claim.")


def capture(repo, commit):
    require(re.fullmatch(r"[0-9a-f]{40}", commit) is not None, "Use a full lowercase commit SHA")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])
    require(git("rev-parse", "--verify", commit + "^{commit}").decode().strip() == commit,
            "Commit did not resolve exactly")
    listing = git("ls-tree", "-r", "-z", "--full-tree", commit, "--", BASE.rstrip("/"),
                  "harness/run.py", "harness/guest.py")
    files, inventory = {}, []
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, blob = metadata.decode().split()
        name = name.decode("utf-8")
        require(kind == "blob" and mode in ("100644", "100755"), "Non-regular member: " + name)
        content = git("cat-file", "blob", blob)
        files[name] = content
        inventory.append(dict(path=name, bytes=len(content), git_blob=blob, sha256=sha(content)))
    require(BASE + "problem.tex" in files, "Comparison not present at selected commit")
    return files, inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--commit", default=PIN)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), "Use a new result path")
    files, inventory = capture(args.repo, args.commit)
    report = audit(files)
    report.update(target_commit=args.commit, file_inventory=inventory,
                  auditor_source_sha256=sha(Path(__file__).read_bytes()),
                  source_boundary="Immutable Git blob reads; current worktree files are not audit inputs.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(target_commit=args.commit, status=report["status"], totals=report["totals"]), indent=2))


if __name__ == "__main__":
    main()
