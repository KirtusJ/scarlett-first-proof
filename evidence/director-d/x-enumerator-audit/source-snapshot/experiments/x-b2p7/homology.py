"""Mod-2 homology of the chord-model complex. Faces of a k-cell: the 2k single smoothings. Over F2 no signs are needed."""
import sys, importlib.util
from itertools import combinations
spec=importlib.util.spec_from_file_location('en',__import__('os').path.join(__import__('os').path.dirname(__file__),'cells.py')); en=importlib.util.module_from_spec(spec); spec.loader.exec_module(en)
def faces(M):
    out=[]
    for p,q in [(p,q) for p,q in combinations(M,2) if en.cross(p,q)]:
        a,b,c,d=sorted(p+q); rest=[x for x in M if x not in (p,q)]
        for sm in (((a,b),(c,d)),((a,d),(b,c))):
            out.append(tuple(sorted(tuple(sorted(x)) for x in rest+list(sm))))
    return out
def cells(w):
    import itertools
    res={}
    for M in en.pairings(tuple(range(len(w)))):
        M=tuple(sorted(tuple(sorted(x)) for x in M))
        k=sum(en.cross(p,q) for p,q in combinations(M,2))
        res.setdefault(k,[]).append(M)
    return res
def rank2(rows):
    rows=[r for r in rows if r]; rank=0
    piv={}
    for r in rows:
        r=set(r)
        while r:
            m=max(r)
            if m in piv: r^=piv[m]
            else: piv[m]=r; rank+=1; break
    return rank
def betti(w):
    # rebuild the valid cell set using en.run's predicate
    valid={}
    counts,chi=en.run(w)
    import functools
    allc=cells(w)
    # validity: recompute via enum's internal rule by filtering faces recursively
    ok=set()
    for k in sorted(allc):
        for M in allc[k]:
            if k==0:
                if all(w[a]==w[b].swapcase() for a,b in M): ok.add(M)
            elif all(F in ok for F in faces(M)) and all(sum(en.cross(p,q) for p,q in combinations(F,2))==k-1 for F in faces(M)):
                ok.add(M)
    byk={}
    for M in ok: byk.setdefault(sum(en.cross(p,q) for p,q in combinations(M,2)),[]).append(M)
    assert {k:len(v) for k,v in byk.items()}=={k:v for k,v in counts.items()}, "cell sets disagree"
    idx={k:{M:i for i,M in enumerate(v)} for k,v in byk.items()}
    K=max(byk); r={}
    for k in range(1,K+1):
        rows=[]
        for M in byk.get(k,[]):
            s=set()
            for F in faces(M): s^={idx[k-1][F]}
            rows.append(s)
        r[k]=rank2(rows)
    b={k:len(byk.get(k,[]))-r.get(k,0)-r.get(k+1,0) for k in range(K+1)}
    return counts,b
for w in sys.argv[1:]: print(w,*betti(w))
