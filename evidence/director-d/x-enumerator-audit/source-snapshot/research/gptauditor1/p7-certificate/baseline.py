#!/usr/bin/env python3
"""Bounded deterministic P7 search; see README for the geometric proof obligation.
No model, network, or third-party dependency. Letters are signed generator IDs.
"""
import argparse
import json
from collections import Counter
from functools import lru_cache
from itertools import combinations, product


def valid(w):
    if not isinstance(w, (tuple, list)) or not 2 <= len(w) <= 10 or len(w) % 2:
        return False
    if any(type(x) is not int or not 1 <= abs(x) <= 5 for x in w):
        return False
    if any(a == c == -b for a, b, c in zip(w, w[1:], w[2:])):
        return False
    stack = []
    for x in w:
        if stack and stack[-1] == -x:
            stack.pop()
        else:
            stack.append(x)
    return not stack


@lru_cache(None)
def pairings(xs):
    if not xs:
        return ((),)
    return tuple(((xs[0], xs[j]),) + p for j in range(1, len(xs))
                 for p in pairings(xs[1:j] + xs[j+1:]))


@lru_cache(None)
def catalogue(n):
    rows = []
    rejected = 0
    for p in pairings(tuple(range(2*n))):
        adj = [set() for _ in p]
        for i, j in combinations(range(n), 2):
            a, b = p[i]; c, d = p[j]
            if a < c < b < d or c < a < d < b:
                adj[i].add(j); adj[j].add(i)
        pending = set(range(n)); req = set(); k = 0
        while pending:
            todo = [pending.pop()]; component = []
            while todo:
                i = todo.pop(); component.append(i)
                for j in adj[i] & pending:
                    pending.remove(j); todo.append(j)
            e = sum(len(adj[i]) for i in component)//2
            if e != len(component)-1:
                rejected += 1
                break
            k += e
            leaves = sorted(x for i in component for x in p[i])
            req.update(tuple(sorted((a, b))) for a, b in
                       zip(leaves, leaves[1:] + leaves[:1]))
        else:
            rows.append((p, k, tuple(sorted(req))))
    return tuple(rows), rejected


def certificate(w):
    if not valid(w):
        raise ValueError('expected a reducible, quasi-reduced word of even length 2..10, signed IDs 1..5')
    n = len(w)//2; rows, rejected = catalogue(n)
    c = [0]*n; accepted = []
    for p, k, req in rows:
        if all(w[a] == -w[b] for a, b in req):
            c[k] += 1
            accepted.append({'pairing': p, 'crossings': k, 'required_inverse_pairs': req})
    return {'word': w, 'cells': c, 'euler': sum((-1)**i*x for i,x in enumerate(c)),
            'pairings_examined': len(rows)+rejected, 'cyclic_rejected': rejected,
            'label_rejected': len(rows)-len(accepted), 'accepted': accepted}


def search():
    # Generic sign words, not initialized with any published witness.
    # First letter positive removes the global inversion symmetry.
    rows = []; witnesses = []; first = None; inspected = 0
    for n in range(1, 6):
        hist = Counter(); tested = 0
        for tail in product((1,-1), repeat=2*n-1):
            w = (1,) + tail
            if not valid(w):
                continue
            c = certificate(w); tested += 1; inspected += 1
            hist[c['euler']] += 1
            if c['euler'] != 1:
                if first is None:
                    first = inspected
                witnesses.append({k:c[k] for k in ('word','cells','euler')})
        rows.append({'length': 2*n, 'tested': tested, 'euler_histogram': dict(hist)})
    return {'rows': rows, 'first_nonunit_index': first, 'witnesses': witnesses,
            'total_words_tested': inspected,
            'scope': 'rank-one words of lengths 2..10 modulo global inversion; no model calls'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--word', help='JSON array of signed generator IDs; otherwise search rank one')
    a = parser.parse_args()
    if a.word is not None:
        if len(a.word.encode('utf-8')) > 4096:
            parser.error('input too large')
        try:
            result = certificate(json.loads(a.word))
        except (ValueError, RecursionError) as exc:
            parser.error(str(exc))
    else:
        result = search()
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
