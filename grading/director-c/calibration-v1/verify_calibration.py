#!/usr/bin/env python3
"""Verify the frozen grade package and its public byte bindings without unmasking.

Run from any directory in a checkout containing the package and the pinned
Git objects. It reads only the local package, the fixed key, and D's public
payload manifest/items. It never reads a selection file, mapping or referee.
"""
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
REPO=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],cwd=HERE,text=True).strip())
KEY_COMMIT="f9e138a9922fef5ad8a47aeb898ff1be3777b036"
PACKAGE_COMMIT="cc422c1ab05010c4d539df347ad0fad4e518b58a"
KEY_PREFIX="grading/director-c/e-batch3-v1/"
PREFIX="evidence/director-d/blind-calibration/package-v1/payload/"
EXPECTED_MANIFEST="dc6a8c76834b0845c8949ce001ca65f530d44743e0f6e12f9760ad5a40ec07e4"
EXPECTED_KEY_MANIFEST="401cebb3b39bdba6b7b46fc1bd877146f7e9509610a2a122b013d610e5040839"
EXPECTED_MAPPING="60ce9e3e699bd1017ebcc4aa24eb69b68e6118063316d1d3d85ac1e9d745c9c9"
def sha(b): return hashlib.sha256(b).hexdigest()
def require(condition,message):
 if not condition: raise ValueError(message)
def git(*args): return subprocess.check_output(["git",*args],cwd=REPO)
def load(name): return json.loads((HERE/name).read_text())
def blob_sha(data): return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
manifest_bytes=git("show",f"{PACKAGE_COMMIT}:{PREFIX}manifest.json")
require(sha(manifest_bytes)==EXPECTED_MANIFEST,"D manifest hash")
manifest=json.loads(manifest_bytes)
grades=load("grades.json")
receipt=load("input-verification.json")
seal=load("seal.json")
process=load("process.json")
order=manifest["presentation_order"]
require(len(order)==len(set(order))==10,"ten unique codes")
require(grades["presentation_order"]==receipt["presentation_order"]==process["root_read_order"]==order,"presentation order")
require(grades["grade_count"]==len(grades["grades"])==10,"complete ten-grade set")
require(grades["key_commit"]==KEY_COMMIT and grades["package_commit"]==PACKAGE_COMMIT,"commit binding")
require(grades["payload_manifest_sha256"]==EXPECTED_MANIFEST and grades["key_manifest_sha256"]==EXPECTED_KEY_MANIFEST,"manifest binding")
require(grades["mapping_commitment"]==EXPECTED_MAPPING,"private mapping commitment identity")
key_files=git("ls-tree","-r","--name-only",KEY_COMMIT,"--",KEY_PREFIX).decode().splitlines()
require(len(key_files)==20,"key inventory")
for name in key_files:
 require((REPO/name).read_bytes()==git("show",f"{KEY_COMMIT}:{name}"),f"changed key: {name}")
require(sha((REPO/KEY_PREFIX/"SHA256SUMS").read_bytes())==EXPECTED_KEY_MANIFEST,"key manifest bytes")
template=json.loads((REPO/KEY_PREFIX/"grade-template.json").read_text())
receipt_hash=sha((HERE/"input-verification.json").read_bytes())
require(grades["binding_receipt_sha256"]==receipt_hash,"receipt binding")
verified_payloads=0
for index,(i,g,ri) in enumerate(zip(manifest["items"],grades["grades"],receipt["items"]),1):
 c=i["code"]
 require(c==g["anonymous_code"]==ri["code"]==order[index-1],"item order/code")
 require(g["presentation_order"]==index and g["problem_id"]==i["problem"]==ri["problem_id"],"problem binding")
 require(set(template)<=set(g),"missing grade-template fields")
 require(g["problem_sha256"]==i["problem_sha256"] and g["document_sha256"]==i["submission_sha256"],"payload digest binding")
 require(g["key_commit"]==KEY_COMMIT and g["key_manifest_sha256"]==EXPECTED_KEY_MANIFEST and g["binding_receipt_sha256"]==receipt_hash,"per-item key binding")
 require(g["grade_frozen_at_utc"]==grades["frozen_at_utc"],"inconsistent freeze")
 require(g["correctness"]["score"] in (-1,-0.5,0,0.5,1),"correctness scale")
 for axis in ("exposition","attribution"): require(g[axis]["score"] in (-1,0,1),f"{axis} scale")
 for axis in ("correctness","exposition","attribution"):
  require(g[axis]["status"]=="assessed" and bool(g[axis]["rationale"]),f"unassessed {axis}")
 require(g["decisive_evidence"] and g["claims_and_obligations"] and g["correctness"]["repair_required"],"missing mathematical evidence")
 require(g["document_status"]["received_complete_bytes"] is True and g["document_status"]["tex_compilation"]=="not_attempted","document status")
 for role in ("problem","submission"):
  raw=git("show",f'{PACKAGE_COMMIT}:{PREFIX}{i[role+"_file"]}')
  require(sha(raw)==i[role+"_sha256"],f"{c} {role} sha256")
  rec=next(f for f in ri["files"] if f["role"]==role)
  require(rec["sha256"]==sha(raw) and rec["git_blob"]==blob_sha(raw) and rec["bytes"]==len(raw),"receipt file binding")
  if role=="submission":
   require(g["document_status"]["bytes"]==len(raw) and g["document_status"]["line_count_splitlines"]==len(raw.splitlines()),"document sizes")
  verified_payloads+=1
 for aux in g["auxiliary_reviews"]:
  raw=(HERE/aux["report_path"]).read_bytes()
  require(sha(raw)==aux["report_sha256"],"auxiliary hash")
  require(i["problem_sha256"] in raw.decode() and i["submission_sha256"] in raw.decode(),"auxiliary input binding")
require(seal["grades_sha256"]==sha((HERE/"grades.json").read_bytes()),"seal grade hash")
require(seal["judgment_count"]==10 and seal["frozen_at_utc"]==grades["frozen_at_utc"],"seal scope")
for name,digest in seal["files"].items(): require(sha((HERE/name).read_bytes())==digest,f"seal file {name}")
lines=(HERE/"SHA256SUMS").read_text().splitlines()
listed={}
for line in lines:
 digest,name=line.split("  ",1)
 require(name not in listed and not Path(name).is_absolute() and ".." not in Path(name).parts,"unsafe/duplicate manifest entry")
 listed[name]=digest
actual={p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and p.name!="SHA256SUMS"}
require(set(listed)==actual,"package inventory mismatch")
for name,digest in listed.items(): require(sha((HERE/name).read_bytes())==digest,f"package file {name}")
require(set(seal["files"])==actual-{"seal.json"},"seal inventory mismatch")
print(json.dumps({"status":"pass","judgments":10,"payload_files_verified":verified_payloads,"key_files_unchanged":len(key_files),"auxiliary_reports_verified":sum(len(g["auxiliary_reviews"]) for g in grades["grades"]),"package_files_in_manifest":len(listed),"grades_sha256":sha((HERE/"grades.json").read_bytes()),"manifest_sha256":sha((HERE/"SHA256SUMS").read_bytes()),"mapping_opened":False,"expected_signs_opened":False,"mathematical_truth_certified_by_script":False},indent=2))
