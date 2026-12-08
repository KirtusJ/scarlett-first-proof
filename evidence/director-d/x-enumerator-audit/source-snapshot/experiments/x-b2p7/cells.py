"""Chord-model enumerator for Batch 2 problem 7 (development check, not yet a validated checker).
Model: a matching is a perfect pairing of positions with inverse letters; chords cross once iff interleaved.
A k-crossing matching is a cell iff each single resolution yields a (k-1)-crossing matching that is itself a cell."""
import sys
from functools import lru_cache
from itertools import combinations
def pairings(idx):
    if not idx: yield (); return
    a=idx[0]
    for t in range(1,len(idx)):
        rest=idx[1:t]+idx[t+1:]
        for p in pairings(rest): yield ((a,idx[t]),)+p
def cross(p,q):
    (i,j),(k,l)=sorted(p),sorted(q)
    return i<k<j<l or k<i<l<j
def run(w):
    inv=lambda x:x.swapcase()
    def crossings(M): return [(p,q) for p,q in combinations(M,2) if cross(p,q)]
    def norm(M): return tuple(sorted(tuple(sorted(x)) for x in M))
    @lru_cache(None)
    def is_cell(M):
        X=crossings(M)
        if not X: return all(w[a]==inv(w[b]) for a,b in M)
        for p,q in X:
            (i,j),(k,l)=sorted([tuple(sorted(p)),tuple(sorted(q))])
            rest=[x for x in M if x not in (p,q)]
            for r in (((i,k),(j,l)) if False else None,):
                pass
            # two smoothings of the crossing among endpoints sorted a<b<c<d
            a,b,c,d=sorted((i,j,k,l))
            for sm in (((a,b),(c,d)),((a,d),(b,c))):
                N=norm(rest+list(sm))
                if len(crossings(N))!=len(X)-1 or not is_cell(N): return False
        return True
    cells={}
    for M in pairings(tuple(range(len(w)))):
        M=norm(M)
        if is_cell(M): cells.setdefault(len(crossings(M)),[]).append(M)
    counts={k:len(v) for k,v in sorted(cells.items())}
    chi=sum((-1)**k*v for k,v in counts.items())
    return counts,chi
if __name__=="__main__":
    w=sys.argv[1]
    print(w,*run(w))
