import itertools, importlib.util, collections
def load(n,f):
    s=importlib.util.spec_from_file_location(n,f); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

h=load('h',__import__('os').path.join(__import__('os').path.dirname(__file__),'homology.py'))
inv=lambda x:x.swapcase()
def reducible(w):
    st=[]
    for x in w:
        if st and st[-1]==inv(x): st.pop()
        else: st.append(x)
    return not st
quasi=lambda w: not any(w[i+1]==inv(w[i]) and w[i+2]==w[i] for i in range(len(w)-2))
def canon(w):
    m={};out=[]
    for x in w:
        k=x.lower()
        if k not in m: m[k]=(chr(97+len(m)),x.islower())
        c,lo=m[k]; out.append(c if x.islower()==lo else c.upper())
    return ''.join(out)
L='aAbBcC'; seen=set(); tally=collections.Counter(); bad=[]
for n in range(2,11,2):
    for t in itertools.product(L,repeat=n):
        w=''.join(t)
        if not reducible(w) or not quasi(w): continue
        c=canon(w)
        if c in seen: continue
        seen.add(c)
        counts,b=h.betti(c)
        tally[tuple(sorted(b.items()))]+=1
        if b.get(0)!=1 or b.get(1,0)!=0: bad.append((c,b))
print(len(seen),dict(tally)); print('b0!=1 or b1!=0:',bad[:10],len(bad))
