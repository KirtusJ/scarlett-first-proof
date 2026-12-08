"""Undirected baseline: all reducible quasi-reduced words of length <= N over r generators, canonical up to relabeling/inversion of generators; report chi != 1."""
import sys, itertools, time
import importlib.util
spec=importlib.util.spec_from_file_location('en',__import__('os').path.join(__import__('os').path.dirname(__file__),'cells.py')); en=importlib.util.module_from_spec(spec); spec.loader.exec_module(en)
inv=lambda x:x.swapcase()
def reducible(w):
    st=[]
    for x in w:
        if st and st[-1]==inv(x): st.pop()
        else: st.append(x)
    return not st
def quasi(w): return not any(w[i+1]==inv(w[i]) and w[i+2]==w[i] for i in range(len(w)-2))
def canon(w):
    m={};out=[]
    for x in w:
        k=x.lower()
        if k not in m: m[k]=(chr(ord('a')+len(m)), x.islower())
        c,lo=m[k]; out.append(c if x.islower()==lo else c.upper())
    return ''.join(out)
N=int(sys.argv[1]); r=int(sys.argv[2])
L=[c for i in range(r) for c in (chr(97+i),chr(65+i))]
seen=set(); t=time.time(); hits=[]; n=0
for n2 in range(2,N+1,2):
    for w in itertools.product(L,repeat=n2):
        w=''.join(w)
        if not reducible(w) or not quasi(w): continue
        c=canon(w)
        if c in seen: continue
        seen.add(c); n+=1
        counts,chi=en.run(c)
        if chi!=1: hits.append((c,counts,chi))
print(f"words checked {n}, time {time.time()-t:.1f}s, chi!=1: {len(hits)}")
for h in hits[:20]: print(h)
