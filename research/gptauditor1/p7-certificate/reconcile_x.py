#!/usr/bin/env python3
"""Reconcile Z1 smoothing admission with GPTAuditor1 forest admission.
Structural comparison is a transcription of Z1's recursion; literal source
is also invoked for a bounded set. No model, no network.
"""
import argparse, importlib.util, json, sys, time, hashlib
from functools import lru_cache
from itertools import combinations
from collections import Counter
from pathlib import Path
def git_blob(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def load(name, path, expected):
    if git_blob(path) != expected:
        raise ValueError(f"{name} does not match its pinned Git blob")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setup():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--z1-cells", type=Path, required=True)
    parser.add_argument("--baseline-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    if a.out.exists():
        parser.error("output exists")
    global b, v, z
    sys.path.insert(0, str(a.baseline_dir))
    b = load("baseline", a.baseline_dir / "baseline.py", "7b63d3c96bca29b08f57888ebf451db54d7a76f3")
    sys.modules["baseline"] = b
    v = load("verify", a.baseline_dir / "verify.py", "1ae8ff4432302d7b7b379cabd4890a6f72d3f46e")
    z = load("z1_cells", a.z1_cells, "0ba75540abc0417fd3906afdd83cb1870a7a6bdf")
    return a

def norm(M): return tuple(sorted(tuple(sorted(e)) for e in M))
@lru_cache(None)
def crosses(M): return tuple((p,q) for p,q in combinations(M,2) if z.cross(p,q))
@lru_cache(None)
def requirements(M):
    X=crosses(M)
    if not X: return frozenset(M)
    req=set()
    for p,q in X:
        a,c,d,e=sorted(p+q)
        rest=[x for x in M if x not in (p,q)]
        for sm in (((a,c),(d,e)),((a,e),(c,d))):
            N=norm(rest+list(sm))
            if len(crosses(N))!=len(X)-1: return None
            r=requirements(N)
            if r is None: return None
            req.update(r)
    return frozenset(req)

def closure(n, req):
    # Conjunction of inverse-label equations. Signed components give an
    # exact canonical representation of those equations over free letters.
    if req is None: return None
    adj=[[] for _ in range(n)]
    for a,c in req: adj[a].append(c); adj[c].append(a)
    color={}; groups=[]
    for a in range(n):
        if a in color: continue
        color[a]=1; todo=[a]; group=[]
        while todo:
            x=todo.pop(); group.append(x)
            for y in adj[x]:
                if y not in color: color[y]=-color[x]; todo.append(y)
                elif color[y]!=-color[x]: return 'inconsistent'
        groups.append(tuple((x,color[x]) for x in sorted(group)))
    return tuple(groups)

def main():
    args=setup(); t=time.perf_counter(); rows=[]; bad=[]; literal=[]; false_input=[]; word_counts=[]; witnesses=[]
    for n in range(1,7):
        rows_b={p:(k,req) for p,k,req in b.catalogue(n)[0]}
        c=Counter()
        for p in b.pairings(tuple(range(2*n))):
            r=requirements(p); q=rows_b.get(p); c['pairings']+=1
            if r is not None: c['smoothing_admitted_structurally']+=1
            if q is not None: c['forest_admitted_structurally']+=1
            if (r is None)!=(q is None) or (q is not None and closure(2*n,r)!=closure(2*n,q[1])):
                bad.append({'n':n,'pairing':p,'smoothing':str(r),'forest':str(q)}); c['mismatch']+=1
            elif q is not None:
                if set(r)!=set(q[1]): c['different_syntax_equivalent']+=1
        rows.append({'length':2*n,**c})
        if n<=5:
            universe=v.words(n)
            rank3=tuple(w for w in universe if max(map(abs,w))<=3)
            word_counts.append({'length':2*n,'all':len(universe),'rank_at_most_3':len(rank3),'additional':len(universe)-len(rank3)})
            for w in universe:
                cert=b.certificate(w)
                if cert['euler']!=1:
                    witnesses.append({'word': ''.join(chr(96+x) if x>0 else chr(64-x) for x in w), 'rank':max(map(abs,w)), 'cells':cert['cells'], 'euler':cert['euler']})
        if n<=4:
            ws=v.words(n)
        elif n==5:
            ws=tuple(w for w in v.words(n) if max(map(abs,w))<=3 and (b.certificate(w)['euler']!=1))
        else: ws=()
        for w in ws:
            s=''.join(chr(96+abs(x)) if x>0 else chr(64+abs(x)) for x in w)
            cnt,chi=z.run(s); c0=b.certificate(w)
            ok=cnt=={i:k for i,k in enumerate(c0['cells']) if k} and chi==c0['euler']
            literal.append({'word':s,'ok':ok})
    # Direct input-domain check against exact Z1 code. Out-of-domain inputs
    # ought to be rejected by a production wrapper, not scored as certificates.
    for w in ('','11','!!','aAaA','aa','a','aABbA'):
        try:
            counts,chi=z.run(w); false_input.append({'word':w,'returned':True,'counts':counts,'euler':chi})
        except Exception as e: false_input.append({'word':w,'returned':False,'error':repr(e)})
    o={'source_git_blob_z1':git_blob(z.__file__),
       'source_git_blob_baseline':git_blob(b.__file__),
       'rows':rows,'word_counts':word_counts,'witnesses':witnesses,'structural_mismatches':bad,'literal_source_cases':len(literal),
       'literal_source_mismatches':[r for r in literal if not r['ok']], 'out_of_domain_raw_calls':false_input,
       'elapsed_seconds':round(time.perf_counter()-t,6), 'scope':'all endpoint pairings through 12 endpoints, parity closure of symbolic smoothing vs forest conditions; literal-source counts checked through 8 endpoints plus six length-10 witnesses; no geometric theorem or model inference'}
    print(json.dumps(o,indent=2)); args.out.write_text(json.dumps(o,indent=2)+'\n',encoding='utf-8')
    if bad or o['literal_source_mismatches']: raise SystemExit(1)
if __name__=='__main__': main()
