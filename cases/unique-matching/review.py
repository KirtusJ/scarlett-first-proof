"""One fresh local review. No case-specific checker or reference answer enters the prompt."""
import argparse
from pathlib import Path
import sys
import json
import hashlib
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "harness"))
from run import server, save

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("server", "weights", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    with args.weights.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e":
        raise ValueError("Unexpected model")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    prompt = (HERE / "candidate.txt").read_text(encoding="utf-8-sig") + (
        "\nAudit this proof. Choose the single most consequential inference yourself. "
        "Design a concrete check that could settle it, carry it out as far as you can, "
        "and report what the evidence establishes about the proof and the claim.")
    body = dict(model="local-proof", temperature=0, seed=17, max_tokens=850,
                messages=[dict(role="user", content=prompt)])
    save(out / "request.json", body)
    with server(args.server.resolve(), args.weights.resolve(), out) as (url, token):
        req = Request(url + "/v1/chat/completions", data=json.dumps(body).encode(),
                      headers={"Content-Type":"application/json","Authorization":"Bearer " + token})
        with urlopen(req, timeout=180) as response:
            save(out / "response.json", json.load(response))
    save(out / "model.json", dict(weights_sha256=digest, seed=17, calls=1))

if __name__ == "__main__":
    main()
