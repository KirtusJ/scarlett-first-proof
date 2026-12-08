#!/usr/bin/env python3
"""Independent exact face traversal against baseline.py, not a geometric proof."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cmp_to_key
from itertools import combinations
from random import Random
import json
import baseline as b


def sub(a,c): return (a[0]-c[0], a[1]-c[1])
def det(a,c): return a[0]*c[1]-a[1]*c[0]
def hit(a,c,d,e):
    u,v=sub(c,a),sub(e,d); den=det(u,v)
    if not den: return None
    t,s=Q(det(sub(d,a),v),den),Q(det(sub(d,a),u),den)
    if 0<t<1 and 0<s<1:
        return t,s,(a[0]+t*u[0],a[1]+t*u[1])
    return None


def face_rows(n):
    # A fixed seed proposes integer vertices on a strictly convex parabola.
    # Reject any polygon that has a triple intersection among disjoint chords.
    rng=Random(20261208+n)
    while True:
        poly=[(x,x*x) for x in sorted(rng.sample(range(1,10**6),4*n))]
        def generic():
            for ends in combinations(range(2*n),6):
                for p in b.pairings(ends):
                    r=hit(*(poly[2*i] for edge in p[:2] for i in edge))
                    if r and det(sub(poly[2*p[2][1]],poly[2*p[2][0]]),sub(r[2],poly[2*p[2][0]]))==0:
                        return False
            return True
        if generic(): break
    rows=[]
    for p in b.pairings(tuple(range(2*n))):
        coords=list(poly); points=[[(Q(0),2*a),(Q(1),2*c)] for a,c in p]
        for i,j in combinations(range(n),2):
            r=hit(*(poly[2*x] for edge in (p[i],p[j]) for x in edge))
            if r:
                t,s,xy=r; assert xy not in coords
                v=len(coords); coords.append(xy); points[i].append((t,v)); points[j].append((s,v))
        adj=defaultdict(list); kinds={}
        def edge(a,c,kind):
            key=tuple(sorted((a,c))); assert key not in kinds
            kinds[key]=kind; adj[a].append(c); adj[c].append(a)
        for i in range(len(poly)): edge(i,(i+1)%len(poly),False)
        for row in points:
            vs=[v for _,v in sorted(row)]
            for a,c in zip(vs,vs[1:]): edge(a,c,True)
        def half(u): return 0 if u[1]>0 or (u[1]==0 and u[0]>=0) else 1
        def cmp(u,v):
            a,c=half(u),half(v)
            if a!=c: return -1 if a<c else 1
            d=det(u,v)
            return -1 if d>0 else 1 if d<0 else 0
        for v,ns in adj.items(): ns.sort(key=cmp_to_key(lambda a,c:cmp(sub(coords[a],coords[v]),sub(coords[c],coords[v]))))
        visited=set(); faces=[]
        for a,ns in adj.items():
            for c in ns:
                start=(a,c); walk=[]; u,v=start
                if start in visited: continue
                while (u,v) not in visited:
                    visited.add((u,v)); walk.append((u,v))
                    u,v=v,adj[v][(adj[v].index(u)-1)%len(adj[v])]
                assert (u,v)==start and len({u for u,_ in walk})==len(walk)
                area=sum(det(coords[u],coords[v]) for u,v in walk); assert area
                faces.append((area,walk))
        assert len(visited)==2*len(kinds) and len(coords)-len(kinds)+len(faces)==2
        assert sum(a<0 for a,_ in faces)==1
        req=set(); bad=False
        for area,walk in faces:
            if area<0: continue
            mask=[kinds[tuple(sorted(e))] for e in walk]
            if all(mask): bad=True; break
            i=mask.index(False); walk=walk[i+1:]+walk[:i+1]; mask=mask[i+1:]+mask[:i+1]
            j=0
            while j<len(walk):
                if not mask[j]: j+=1; continue
                a=walk[j][0]
                while j<len(walk) and mask[j]: c=walk[j][1]; j+=1
                assert a<len(poly) and c<len(poly) and a%2==c%2==0 and a!=c
                req.add(tuple(sorted((a//2,c//2))))
        rows.append((p,len(coords)-len(poly),None if bad else tuple(sorted(req))))
    return rows


def words(n):
    # Generate all signed normal forms, without using the baseline search.
    def visit(w,stack,rank):
        if len(w)==2*n:
            if not stack: yield w
            return
        opts=list(range(1,rank+1))+list(range(-1,-rank-1,-1))
        if rank<n: opts.append(rank+1)
        for x in opts:
            if len(w)>=2 and w[-2]==x==-w[-1]: continue
            s=stack[:-1] if stack and stack[-1]==-x else stack+(x,)
            if len(s)<=2*n-len(w)-1:
                yield from visit(w+(x,),s,max(rank,abs(x)))
    return tuple(visit((),(),0))


def main():
    results=[]
    for n in range(1,6):
        rows=face_rows(n)
        compact={p:(k,req) for p,k,req in b.catalogue(n)[0]}
        for p,k,req in rows:
            assert compact.get(p)==(None if req is None else (k,req))
        hist=Counter(); witnesses=[]
        for w in words(n):
            assert b.valid(w)
            c=[sum(k==i and req is not None and all(w[a]==-w[z] for a,z in req) for _,k,req in rows) for i in range(n)]
            assert c==b.certificate(w)['cells']
            chi=sum((-1)**i*x for i,x in enumerate(c)); hist[chi]+=1
            if chi!=1: witnesses.append({'word':w,'cells':c,'euler':chi})
        results.append({'length':2*n,'pairings':len(rows),'words':sum(hist.values()),'euler_histogram':dict(hist),'witnesses':witnesses})
    assert [r['words'] for r in results]==[1,4,28,302,4228]
    assert [len(r['witnesses']) for r in results]==[0,0,0,0,6]
    assert b.certificate((1,-1,2,-2,1,-1,3,-3,1,-1))['cells']==[5,6,3,0,0]
    assert b.certificate((1,-1,-1,1,1,-1,-1,1,1,-1))['cells']==[7,9,4,0,0]
    bad=([],[True,-1],[1,1],[1,-1,1,-1],[1.0,-1],{'word':[1,-1]},[6,-6],[1]*12)
    for w in bad:
        try: b.certificate(w)
        except ValueError: pass
        else: raise AssertionError(w)
    print(json.dumps({'results':results,'pairing_checks':sum(r['pairings'] for r in results),'word_checks':sum(r['words'] for r in results),'invalid_input_controls':len(bad),'disagreements':0},indent=2,sort_keys=True))


if __name__=='__main__': main()
