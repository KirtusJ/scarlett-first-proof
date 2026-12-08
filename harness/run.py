"""One unattended solver/reviewer pilot with an exact PCP OS adjudicator."""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import secrets
import socket
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from guest import verify

def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def polynomial(coefficients):
    terms=[]
    for degree,c in enumerate(coefficients):
        if c:
            power=["","n","n^2","n^3","n^4"][degree]
            factor="" if degree and abs(c)==1 else str(abs(c))
            terms.append(("-" if c<0 else "+")+factor+power)
    return "".join(reversed(terms)).lstrip("+") or "0"

@contextmanager
def server(exe, weights, out):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    token=secrets.token_hex(24)
    url=f"http://127.0.0.1:{port}"
    with (out/"server.log").open("wb") as log:
        process=subprocess.Popen([exe,"-m",weights,"--host","127.0.0.1","--port",str(port),
                                  "--alias","local-proof","--api-key",token,"-c","2048",
                                  "-t","4","-np","1","--no-webui"],stdout=log,stderr=log,
                                 creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            deadline=time.monotonic()+90
            while time.monotonic()<deadline:
                if process.poll() is not None:
                    raise RuntimeError("Inference server exited; see server.log")
                try:
                    with urlopen(Request(url+"/health",headers={"Authorization":"Bearer "+token}),timeout=2) as r:
                        if json.load(r).get("status")=="ok": break
                except (URLError,TimeoutError):
                    pass
                time.sleep(.3)
            else:
                raise TimeoutError("Inference server did not become ready")
            yield url,token
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

def ask(connection,out,name,prompt,field,options):
    schema={"type":"object","properties":{field:{"type":"integer","enum":options},
            "reason":{"type":"string"}},"required":[field,"reason"],"additionalProperties":False}
    body={"model":"local-proof","messages":[{"role":"user","content":prompt}],
          "temperature":0,"seed":17,"max_tokens":220,"response_format":{
          "type":"json_schema","json_schema":{"name":"proof_step","schema":schema}}}
    save(out/(name+"-request.json"),body)
    url,key=connection
    req=Request(url+"/v1/chat/completions",data=json.dumps(body).encode(),
                headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
    with urlopen(req,timeout=90) as r:
        response=json.load(r)
    save(out/(name+"-response.json"),response)
    choice=response["choices"][0]
    if choice["finish_reason"]=="length":
        # Preserve the truncated attempt. Retry once with only the typed decision.
        save(out/(name+"-truncated-request.json"),body)
        save(out/(name+"-truncated-response.json"),response)
        del schema["properties"]["reason"]
        schema["required"]=[field]
        body["messages"][0]["content"]+=" Return only the integer field in JSON."
        body["max_tokens"]=32
        save(out/(name+"-request.json"),body)
        req.data=json.dumps(body).encode()
        with urlopen(req,timeout=90) as r:
            response=json.load(r)
        save(out/(name+"-response.json"),response)
        choice=response["choices"][0]
    if choice["finish_reason"]!="stop": raise ValueError("Incomplete model reply")
    value=json.loads(choice["message"]["content"])[field]
    if type(value) is not int or value not in options: raise ValueError("Invalid proof packet")
    return value

def proof_tex(expr,divisor,m):
    residues=", ".join(str(i) for i in range(m))
    return "\n".join([r"\documentclass{article}",r"\usepackage{amsmath}",r"\begin{document}",
        fr"For every integer \(n\), \({divisor}\mid P(n)\), where \(P(n)={expr}\).",
        fr"For residues \(r={residues}\), direct substitution gives \(P(r)\equiv 0\pmod{{{m}}}\) in each case.",
        fr"Every integer has one of these residues. Integer polynomials preserve congruences, so \({m}\mid P(n)\).",
        fr"Since \({divisor}\mid {m}\), the claim follows.",r"\end{document}",""])

def run(args):
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    data=json.loads(args.problem.read_text(encoding="utf-8-sig"))
    coeff,divisor=data["coefficients"],data["divisor"]
    if type(coeff) is not list or not 1<=len(coeff)<=5 or any(type(c) is not int or abs(c)>1000 for c in coeff):
        raise ValueError("Expected 1 to 5 bounded integer coefficients, constant term first")
    if type(divisor) is not int or not 2<=divisor<=9: raise ValueError("Expected divisor 2 through 9")
    if args.controls and (coeff!=[0,-1,1] or divisor!=2):
        raise ValueError("Paired controls are defined only for parity.json")
    expr=polynomial(coeff)
    problem=f"Prove that {divisor} divides P(n)={expr} for every integer n."
    with args.weights.open("rb") as f: weight_hash=hashlib.file_digest(f,"sha256").hexdigest()
    if args.expected_sha256 and weight_hash!=args.expected_sha256.lower():
        raise ValueError("Unexpected model digest")
    save(out/"run-input.json",dict(problem=data,model_sha256=weight_hash,model_file=args.weights.name,
         server=args.server.name,controls=args.controls,method="ACR Core 1.0, bounded delegated continuation",
         core_descriptor="f15686b385002bf597c2625bc18e98a390531a21ce91f64bdb249f2fe04a86a7",
         question="Does this residue proof establish the supplied divisibility claim?",
         criterion="Check every residue and the implication from the proposed modulus to the target divisor.",
         fallback="Withhold failed proofs. An operational failure aborts the run.",
         source_sha256={p:hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
                        for p in ("run.py","guest.py","check.c")}))
    started=time.monotonic()
    with server(args.server.resolve(),args.weights.resolve(),out) as connection:
        modulus=ask(connection,out,"solver",problem+" Construct a proof by checking every residue "
            "modulo one integer m in 2..9. Give m as modulus and a short reason why your lemma implies the claim.",
            "modulus",list(range(2,10)))
        candidates={}
        def capture(label,m):
            candidates[label]=proof_tex(expr,divisor,m).encode()
            (out/(label+"-candidate.tex")).write_bytes(candidates[label])
        def review(label,m,candidate):
            return ask(connection,out,label,problem+"\nCandidate proof:\n"+candidates[candidate].decode()+
                f"\nA candidate uses the lemma: {m} divides P(n) "
                "for all integers n. Independently calculate a residue that falsifies the lemma. "
                "Return witness 0 through 9 and explain your calculation, or -1 if none exists.",
                "witness",list(range(-1,10)))
        capture("unattended",modulus)
        cases=[("unattended",modulus,review("reviewer",modulus,"unattended"))]
        if args.controls:
            capture("false-lemma",4)
            cases.append(("false-lemma",4,review("false-lemma-reviewer",4,"false-lemma")))
            capture("mistaken-objection",2)
            cases.append(("mistaken-objection",2,2))
    decisions=verify(coeff,divisor,[(m,w) for label,m,w in cases],out)
    findings=[]
    for (label,m,w),(_,bad,objection,decision) in zip(cases,decisions,strict=True):
        findings.append(dict(case=label,modulus=m,proposed_witness=w,first_bad_residue=bad,
                             objection=objection,decision=decision,
                             candidate_sha256=hashlib.sha256(candidates[label]).hexdigest()))
        if decision=="accept":
            (out/(label+".tex")).write_bytes(candidates[label])
    controls_pass=(findings[1]["decision"]=="abstain" and findings[1]["first_bad_residue"]=="2" and
                   findings[2]["decision"]=="accept" and findings[2]["objection"]=="dismissed") if args.controls else None
    save(out/"result.json",dict(elapsed_seconds=round(time.monotonic()-started,2),findings=findings,
                                controls_pass=controls_pass))
    print(json.dumps(findings))
    if controls_pass is False: raise RuntimeError("Paired controls failed")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ["problem","server","weights","out"]: parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--expected-sha256")
    parser.add_argument("--controls",action="store_true")
    run(parser.parse_args())
