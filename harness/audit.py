"""Read a completed pilot after exit and independently check its published decisions."""
import argparse
import hashlib
import json
from pathlib import Path

def require(ok, message):
    if not ok:
        raise ValueError(message)

def audit(directory):
    def read(name):
        return json.loads((directory/name).read_text(encoding="utf-8"))
    def digest(name):
        return hashlib.sha256((directory/name).read_bytes()).hexdigest()
    inputs=read("run-input.json")
    packet=read("packet.json")
    receipt=read("guest-receipt.json")
    findings=read("result.json")["findings"]
    serial=(directory/"guest-serial.log").read_text(errors="replace")
    for name,key in [("packet.json","packet_sha256"),("FPCHECK.ELF","elf_sha256"),
                     ("guest-serial.log","serial_sha256")]:
        require(digest(name)==receipt[key],name+" digest mismatch")
    require("FIRST_PROOF "+receipt["packet_sha256"]+" " in serial and
            receipt["kernel_register_head"] in serial and "FPCheck ended DONE: exit 0" in serial,
            "Guest read-back mismatch")
    for k in ("coefficients","divisor"):
        require(packet[k]==inputs["problem"][k],"Problem differs from guest packet")
    def model_field(role, field):
        response=read(role+"-response.json")["choices"][0]
        require(response["finish_reason"]=="stop","Incomplete "+role)
        return json.loads(response["message"]["content"])[field]
    expected=[("unattended",model_field("solver","modulus"),model_field("reviewer","witness"))]
    if inputs["controls"]:
        expected.extend([("false-lemma",4,model_field("false-lemma-reviewer","witness")),
                         ("mistaken-objection",2,2)])
    for i,((name,m,w),row,guest,typed) in enumerate(zip(expected,findings,receipt["results"],packet["packets"],strict=True)):
        require((row["case"],row["modulus"],row["proposed_witness"])==(name,m,w)
                and typed==[m,w],"Model/fixture and packet disagree")
        def value(x):
            return sum(c*x**j for j,c in enumerate(packet["coefficients"]))
        bad=next((str(x) for x in range(m) if value(x)%m),"-")
        obj="none" if w<0 else ("upheld" if value(w)%m else "dismissed")
        decision="accept" if bad=="-" and m%packet["divisor"]==0 else "abstain"
        wanted=[str(i),bad,obj,decision]
        require(wanted==guest and [row["first_bad_residue"],row["objection"],row["decision"]]==wanted[1:],
                "Independent exact arithmetic disagrees")
        require(f"case={i} bad={bad} objection={obj} decision={decision} " in serial,"Missing serial result")
        candidate=digest(name+"-candidate.tex")
        require(candidate==row["candidate_sha256"],"Candidate changed")
        if decision=="accept":
            require(digest(name+".tex")==candidate,"Accepted proof differs from frozen candidate")
        else:
            require(not (directory/(name+".tex")).exists(),"Withheld proof exported")
    print(f"PASS: {len(expected)} dispositions, model-to-packet binding, serial/ELF hashes and proof exports")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    audit(parser.parse_args().directory)
