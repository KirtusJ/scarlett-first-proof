"""Exact, bounded graph inspector. Inputs use zero-based indices in equal parts."""
from itertools import permutations
import json
import sys


def inspect_graph(query):
    if not isinstance(query, dict) or set(query) != {"n", "edges"}:
        raise ValueError("Expected exactly n and edges")
    n, edges = query["n"], query["edges"]
    if type(n) is not int or not 1 <= n <= 6:
        raise ValueError("Each part must have 1 through 6 vertices")
    if not isinstance(edges, list) or len(edges) > n*n:
        raise ValueError("Invalid edge list")
    pairs = set()
    for edge in edges:
        if not isinstance(edge, list) or len(edge) != 2 or any(
                type(i) is not int or not 0 <= i < n for i in edge):
            raise ValueError("Invalid endpoint")
        pair = tuple(edge)
        if pair in pairs:
            raise ValueError("Duplicate edge")
        pairs.add(pair)
    matches = [p for p in permutations(range(n)) if
               all((i,j) in pairs for i,j in enumerate(p))]
    return dict(left_degrees=[sum(i == k for i,j in pairs) for k in range(n)],
                right_degrees=[sum(j == k for i,j in pairs) for k in range(n)],
                perfect_matching_count=len(matches),
                example_matching=list(matches[0]) if matches else None)


if __name__ == "__main__":
    try:
        print(json.dumps(inspect_graph(json.load(sys.stdin)), sort_keys=True))
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}))
        sys.exit(2)
