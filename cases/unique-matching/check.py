"""Enumerate labelled bipartite graphs containing the diagonal perfect matching."""
from itertools import permutations
import json
from pathlib import Path
import sys

def matchings(n, arcs):
    return [p for p in permutations(range(n))
            if all(i == j or (i, j) in arcs for i, j in enumerate(p))]

def cyclic_after_contraction(n, arcs):
    # Union-find treats antiparallel arcs as two distinct undirected edges.
    parent = list(range(n))
    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i, j in sorted(arcs):
        a, b = root(i), root(j)
        if a == b:
            return True
        parent[a] = b
    return False

def census():
    rows = []
    witness = None
    for n in range(1, 4):
        slots = [(i, j) for i in range(n) for j in range(n) if i != j]
        unique = false_forest = failures = 0
        for mask in range(1 << len(slots)):
            arcs = {edge for bit, edge in enumerate(slots) if mask & (1 << bit)}
            matches = matchings(n, arcs)
            if len(matches) != 1:
                continue
            unique += 1
            left = [1 + sum(i == k for i, j in arcs) for k in range(n)]
            right = [1 + sum(j == k for i, j in arcs) for k in range(n)]
            failures += int(1 not in left or 1 not in right)
            if cyclic_after_contraction(n, arcs):
                false_forest += 1
                if witness is None:
                    witness = dict(n=n, nonmatching_edges=sorted(arcs), perfect_matchings=matches,
                                   left_degrees=left, right_degrees=right)
        rows.append(dict(n=n, graphs=1 << len(slots), unique=unique,
                         false_forest=false_forest, theorem_failures=failures))
    controls = {}
    for name, arcs in {"transitive_triangle": {(0,1),(0,2),(1,2)},
                       "directed_triangle": {(0,1),(1,2),(2,0)}}.items():
        controls[name] = dict(arcs=sorted(arcs), cyclic=cyclic_after_contraction(3, arcs),
                              perfect_matchings=matchings(3, arcs))
    return dict(rows=rows, first_witness=witness, controls=controls)

if __name__ == "__main__":
    result = json.dumps(census(), indent=2)
    if sys.argv[1:] == ["--verify"]:
        expected = json.loads(Path(__file__).with_name("census.json").read_text())
        if json.loads(result) != expected:
            raise SystemExit("Mismatch with recorded census")
        print("Verified the complete census, first witness and both triangle controls.")
    else:
        print(result)
