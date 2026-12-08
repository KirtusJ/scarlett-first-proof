#!/usr/bin/env python3
"""Bounded deterministic X audit orchestration; retain every subprocess outcome."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent
SNAPSHOT = BASE / "source-snapshot"
PR20 = SNAPSHOT / "research/gptauditor1/p7-certificate"
X = SNAPSHOT / "experiments/x-b2p7"
PUBLISHED = [1,-1,2,-2,1,-1,3,-3,1,-1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True)
    snapshots = args.out / "auditor-source"
    snapshots.mkdir()
    for filename in ["run_controls.py", "independent_faces.py"]:
        shutil.copyfile(BASE / filename, snapshots / filename)
    commands = [
        ("PR20-published", [sys.executable,"-B",str(PR20/"baseline.py"),"--word",json.dumps(PUBLISHED)], 0, "published"),
        ("PR20-rank-one-search", [sys.executable,"-B",str(PR20/"baseline.py")], 0, "search"),
        ("PR20-verify", [sys.executable,"-B",str(PR20/"verify.py")], 0, "verify"),
        ("X-published-cells", [sys.executable,"-B",str(X/"cells.py"),"aAbBaAcCaA"], 0, "X-cells"),
        ("X-published-homology", [sys.executable,"-B",str(X/"homology.py"),"aAbBaAcCaA"], 0, "X-homology"),
    ]
    bad = [
        ("empty", []), ("boolean", [True,-1]), ("irreducible", [1,1]),
        ("non-quasi-reduced", [1,-1,1,-1]), ("float", [1.0,-1]),
        ("object", {"word":[1,-1]}), ("id-out-of-range", [6,-6]),
        ("too-many-letters", [1]*12), ("odd-length", [1,-1,2]), ("zero-id", [0,0])]
    bad_args = [(name,json.dumps(value)) for name,value in bad]
    bad_args += [("malformed-json","["), ("oversize-argument"," "*4097+"[1,-1]")]
    for name, word in bad_args:
        commands.append(("PR20-invalid-"+name, [sys.executable,"-B",str(PR20/"baseline.py"),"--word",word], 2, "invalid"))
    for name, argv, code in [
        ("empty", [""], 0), ("irreducible", ["aa"], 0),
        ("non-quasi-reduced", ["aAaA"], 0), ("nonletter", ["11"], 0), ("missing-argument", [], 1)]:
        commands.append(("X-contract-"+name, [sys.executable,"-B",str(X/"cells.py"),*argv], code, "X-contract"))
    commands.append(("D-independent-faces", [sys.executable,"-B",str(BASE/"independent_faces.py"),
        "--baseline",str(PR20/"baseline.py"),"--cells",str(X/"cells.py"),
        "--out",str(args.out/"independent-faces-report.json")], 0, "independent"))
    plan = {"schema":"director-d-X-control-plan/1", "created_utc":datetime.now(timezone.utc).isoformat(),
            "commands":[{"name":name,"argv":argv,"expected_exit":code,"kind":kind} for name,argv,code,kind in commands],
            "interpretation":"Expected acceptance of invalid X words is a contract limitation, not a passing rejection control.",
            "limits":"No X search.py/sweep.py run, no new broad search, no model calls, no geometric completeness proof.",
            "independent_scope":"1069 exact chord diagrams and twelve selected words, with independently generated involutions and actual face-boundary connected components."}
    write(args.out/"plan.json",plan)
    records=[]
    for index,(name,argv,expected,kind) in enumerate(commands,1):
        print(f"{index:02d}/{len(commands)} {name}",flush=True)
        folder=args.out/f"{index:02d}-{name}"
        folder.mkdir()
        record={"index":index,"name":name,"argv":argv,"cwd":str(BASE),"expected_exit":expected,
                "kind":kind,"started_utc":datetime.now(timezone.utc).isoformat(),"timeout_seconds":60}
        write(folder/"request.json",record)
        begin=time.perf_counter()
        try:
            result=subprocess.run(argv,cwd=BASE,capture_output=True,timeout=60,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
            code,stdout,stderr=result.returncode,result.stdout,result.stderr
            record["timed_out"]=False
        except subprocess.TimeoutExpired as error:
            code,stdout,stderr=None,error.stdout or b"",error.stderr or b""
            record["timed_out"]=True
        record.update(exit=code,elapsed_seconds=time.perf_counter()-begin,
                      expected_exit_observed=code==expected)
        for stream,raw in [("stdout",stdout),("stderr",stderr)]:
            (folder/(stream+".bin")).write_bytes(raw)
            record[stream+"_sha256"]=sha(raw)
            record[stream+"_bytes"]=len(raw)
        try:
            if kind=="published" and code==0:
                value=json.loads(stdout)
                record["result"]={k:value[k] for k in ["cells","euler","pairings_examined","cyclic_rejected","label_rejected"]}
                record["accepted_count"]=len(value["accepted"])
                record["content_check"]=value["cells"]==[5,6,3,0,0] and value["euler"]==2 and value["pairings_examined"]==945
                record["matches_deposited_stdout_sha256"]=sha(stdout)=="e43851925539b2c6b030ba472d43d0d14c693b8f13744fdc3b259853e31e2388"
            elif kind=="search" and code==0:
                value=json.loads(stdout)
                record["result"]={k:value[k] for k in ["total_words_tested","first_nonunit_index","witnesses"]}
                record["content_check"]=value["total_words_tested"]==37 and value["first_nonunit_index"]==31
                record["matches_deposited_stdout_sha256"]=sha(stdout)=="4abc72a4177c83c2da9b3a3a49617f0452d64401c465bc4daea26f9d1c9b2ede"
            elif kind=="verify" and code==0:
                value=json.loads(stdout)
                record["result"]={k:value[k] for k in ["pairing_checks","word_checks","invalid_input_controls","disagreements"]}
                record["content_check"]=record["result"]=={"pairing_checks":1069,"word_checks":4563,"invalid_input_controls":8,"disagreements":0}
                record["matches_deposited_stdout_sha256"]=sha(stdout)=="bdbe8b57a87bb21d1d8eb9f44a6a27e86b2c37552d60f4bf96a91fc0b941e686"
            elif kind=="X-cells" and code==0:
                text=stdout.decode().removeprefix("aAbBaAcCaA ").strip()
                count_text,chi=text.rsplit(" ",1)
                record["result"]={"counts":ast.literal_eval(count_text),"euler":int(chi)}
                record["content_check"]=record["result"]=={"counts":{0:5,1:6,2:3},"euler":2}
            elif kind=="X-homology" and code==0:
                text=stdout.decode().removeprefix("aAbBaAcCaA ").strip()
                counts,betti=ast.literal_eval("("+text.replace("} {","}, {")+")")
                record["result"]={"counts":counts,"betti_F2":betti}
                record["content_check"]=counts=={0:5,1:6,2:3} and betti=={0:1,1:0,2:1}
            elif kind=="invalid":
                record["content_check"]=code==2 and stdout==b"" and b"error:" in stderr
            elif kind=="independent" and code==0:
                value=json.loads(stdout)
                record["result"]=value
                record["content_check"]=value["pairing_checks"]==1069 and value["pairing_disagreements"]==0 and value["word_checks"]==12 and value["all_words_match"]
            elif kind=="X-contract":
                record["content_check"]=code==expected
                record["contract_refusal"]="not present" if code==0 else "IndexError crash for missing argument"
        except Exception as error:
            record["collector_error"]={"type":type(error).__name__,"message":str(error)}
            record["content_check"]=False
        record["expected_observation_met"]=record["expected_exit_observed"] and record.get("content_check",False)
        write(folder/"execution.json",record)
        records.append(record)
    independent_path=args.out/"independent-faces-report.json"
    independent=json.loads(independent_path.read_text()) if independent_path.exists() else None
    report={"schema":"director-d-X-enumerator-audit/1","records":records,
            "subprocesses_executed":len(records),"expected_observations_met":sum(r["expected_observation_met"] for r in records),
            "producer_fixture_processes":5,"PR20_invalid_CLI_processes":12,"X_contract_CLI_processes":5,
            "independent_reference_processes":1,
            "independent_API_calls":{k:independent[k] for k in ["catalogue_API_calls","certificate_API_calls","X_run_API_calls"]} if independent else None,
            "new_model_inference_calls":0,"geometric_completeness_certified":False,
            "source_sha256":{name:sha((BASE/name).read_bytes()) for name in ["run_controls.py","independent_faces.py"]}}
    write(args.out/"report.json",report)
    print(json.dumps({k:v for k,v in report.items() if k not in ["records","source_sha256"]},sort_keys=True,indent=2),flush=True)
    return 0 if report["expected_observations_met"]==len(records) else 1


if __name__=="__main__":
    raise SystemExit(main())
