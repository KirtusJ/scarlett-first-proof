"""Audit pinned calibration hashes, explicit referee numbers and rounded averages.

Detailed source identities and numbers go only to --private-report. Public output
is aggregate. No proof grading, E output or random-code mapping is involved.
"""
import argparse
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess

PIN = "e119fe4b8d758c1762a5c9ee4a145761bf69b4c1"
UPSTREAM = "5908aab1a1067d0e858294950537d0c471d7bb7f"
CALIBRATION = "experiments/e-batch3/calibration.json"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args])


def blob(repo,pin,path):
    return git(repo,"show",pin+":"+path)


def selected_systems(label):
    # This spells out an interpretation left implicit in the frozen selection.
    hashed={i:sha(f"{label}:humanize:{i}".encode("utf-8")) for i in range(1,11)}
    humanize=set(sorted(hashed,key=hashed.get)[:5])
    choices={}
    for i in range(1,11):
        if i in humanize:
            choices[i]="humanize"
        else:
            available=["astra","siege","proofcouncil","merlean"]
            if i in {3,4,6,8,9,10}:
                available.remove("siege")
            choices[i]=available[int(sha(f"{label}:other:{i}".encode("utf-8")),16)%len(available)]
    return choices


def explicit_score(raw):
    text=raw.decode("utf-8")
    start=re.search(r"\\paragraph\{Correctness[^}]*\}",text,re.I)
    if start is None:
        raise ValueError("Missing Correctness heading")
    rest=text[start.end():]
    end=re.search(r"\\paragraph\{(?:Exposition|Attribution)[^}]*\}",rest,re.I)
    segment=rest[:end.start()] if end else rest
    lines=[line for line in segment.splitlines() if re.search(r"\bScore:",line,re.I)]
    if len(lines)!=1:
        raise ValueError("Expected exactly one explicit correctness Score line")
    tail=re.split(r"\bScore:",lines[0],maxsplit=1,flags=re.I)[1].strip()
    tail=re.sub(r"^\\textcolor\{[^}]+\}\{","",tail)
    tail=tail.lstrip(" "+chr(36)+"{")
    match=re.match(r"-?\d+(?:\.\d+)?",tail)
    if match is None:
        raise ValueError("Unsupported marked score format")
    value=Fraction(match.group())
    if not -1<=value<=1:
        raise ValueError("Score outside declared correctness scale")
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--private-report",type=Path,required=True)
    parser.add_argument("--public-report",type=Path,required=True)
    args=parser.parse_args()
    if args.private_report.exists() or args.public_report.exists():
        raise ValueError("Use new report files")
    calibration_bytes=blob(args.repo,PIN,CALIBRATION)
    calibration=json.loads(calibration_bytes)
    if git(args.source,"rev-parse","HEAD").decode().strip()!=UPSTREAM:
        raise ValueError("Unexpected source checkout")
    items=calibration["items"]
    if [item["problem"] for item in items]!=[f"prob-{i:03d}" for i in range(1,11)]:
        raise ValueError("Unexpected item inventory")
    selection=selected_systems("E-calibration-v1")
    rows=[]
    for item in items:
        number=int(item["problem"].split("-")[1])
        system=item["system"]
        if system not in {"humanize","astra","siege","proofcouncil","merlean"}:
            raise ValueError("Unknown system")
        expected_path=f"batch-3-AI-solutions/problem-{number:02d}/{system}.tex"
        if item["path"]!=expected_path:
            raise ValueError("Noncanonical selected submission path")
        submission=blob(args.source,UPSTREAM,expected_path)
        directory=f"batch-3-reviews/problem-{number:02d}/{system}/"
        paths=[path for path in git(args.source,"ls-tree","-r","--name-only",UPSTREAM,directory).decode().splitlines()
               if re.fullmatch(re.escape(directory)+r"reviewer-\d+\.tex",path)]
        if not paths:
            raise ValueError("No reviewer records")
        reviews=[]
        for path in paths:
            raw=blob(args.source,UPSTREAM,path)
            score=explicit_score(raw)
            reviews.append(dict(path=path,bytes=len(raw),sha256=sha(raw),
                                score_numerator=score.numerator,score_denominator=score.denominator))
        average=sum((Fraction(row["score_numerator"],row["score_denominator"]) for row in reviews),Fraction(0))/len(reviews)
        rounded=(Decimal(average.numerator)/Decimal(average.denominator)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
        criterion=item["required_sign_from_C"]
        if criterion not in {"positive","negative","reported only"}:
            raise ValueError("Unexpected calibration sign rule")
        sign_agrees=average>0 if criterion=="positive" else average<0 if criterion=="negative" else None
        checks=dict(submission_sha256=sha(submission)==item["sha256"],
                    submission_checkout_bytes=(args.source/expected_path).read_bytes()==submission,
                    declared_rounded_average=rounded==Decimal(str(item["referee_correctness_average"])),
                    conditional_selection=selection[number]==system,
                    decisive_sign=sign_agrees is not False)
        rows.append(dict(problem=item["problem"],system=system,path=expected_path,
                         submission_sha256=sha(submission),reviews=reviews,
                         exact_mean_numerator=average.numerator,exact_mean_denominator=average.denominator,
                         rounded_mean=str(rounded),declared_average=item["referee_correctness_average"],
                         criterion=criterion,decisive_sign_agrees=sign_agrees,checks=checks,passed=all(checks.values())))
    v2=selected_systems("E-calibration-v2")
    overlap=sum(selection[i]==v2[i] for i in range(1,11))
    private=dict(schema="director-d-calibration-numeric-audit/1",audited_utc=datetime.now(timezone.utc).isoformat(),
                 protocol_commit=PIN,upstream_commit=UPSTREAM,calibration_sha256=sha(calibration_bytes),
                 script_sha256=sha(Path(__file__).read_bytes()),items=rows,
                 selection_interpretation="Unpadded decimal <p>, UTF-8, SHA-256 as unsigned big-endian integer; matches current items but encoding is not specified by the frozen text",
                 v2_same_item_count_without_exclusion=overlap,
                 scope="Numeric source verification only; no C grade, E output, random mapping or blind handoff")
    private_bytes=(json.dumps(private,indent=2)+"\n").encode()
    args.private_report.parent.mkdir(parents=True,exist_ok=True)
    with args.private_report.open("xb") as out:
        out.write(private_bytes)
    args.private_report.chmod(0o600)
    public=dict(schema="director-d-calibration-aggregate-audit/1",protocol_commit=PIN,upstream_commit=UPSTREAM,
                calibration_sha256=sha(calibration_bytes),script_sha256=sha(Path(__file__).read_bytes()),
                detailed_numeric_report_sha256=sha(private_bytes),
                selected_submission_count=len(rows),
                selected_submission_hashes_match=sum(row["checks"]["submission_sha256"] for row in rows),
                explicit_referee_scores=sum(len(row["reviews"]) for row in rows),
                rounded_averages_match=sum(row["checks"]["declared_rounded_average"] for row in rows),
                decisive_sign_checks=sum(row["decisive_sign_agrees"] is not None for row in rows),
                decisive_sign_checks_match=sum(row["decisive_sign_agrees"] is True for row in rows),
                record_only_items=sum(row["decisive_sign_agrees"] is None for row in rows),
                conditional_selection_matches=sum(row["checks"]["conditional_selection"] for row in rows),
                selection_encoding_explicit_in_protocol=False,
                v2_same_item_count_without_exclusion=overlap,
                passed=all(row["passed"] for row in rows),
                model_calls=0,e_outputs_opened=0,c_calibration_grades_observed=0,random_mapping_created=False,
                limitations=["Only explicit numeric correctness scores and source hashes were audited.",
                             "This is not C's calibration result or an independent mathematical grade.",
                             "Changing a deterministic selection label alone does not guarantee unseen calibration items.",
                             "A matching public aggregate does not authenticate private custody or a blinded handoff."])
    args.public_report.parent.mkdir(parents=True,exist_ok=True)
    args.public_report.write_text(json.dumps(public,indent=2)+"\n")
    print(json.dumps(public,indent=2))
    return 0 if public["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
