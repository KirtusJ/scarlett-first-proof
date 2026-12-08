#!/usr/bin/env python3
"""D's finite straight-chord face-component check; no geometric completeness claim."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import importlib.util
import json
from math import prod
from pathlib import Path
from random import Random
import time


def require(value, message):
    if not value:
        raise ValueError(message)


def perfect_involutions(size):
    """Iterative fixed-point-free involutions; no producer pairing generator."""
    stack = [((-1,) * size, (1 << size) - 1)]
    while stack:
        partners, unused = stack.pop()
        if not unused:
            yield tuple((i, p) for i, p in enumerate(partners) if i < p)
            continue
        i = (unused & -unused).bit_length() - 1
        remaining = unused & ~(1 << i)
        for j in range(size - 1, i, -1):
            if remaining & (1 << j):
                next_partners = list(partners)
                next_partners[i], next_partners[j] = j, i
                stack.append((tuple(next_partners), remaining & ~(1 << j)))


def minus(a, b):
    return a[0] - b[0], a[1] - b[1]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def segment_intersection(a, b, c, d):
    u, v, offset = minus(b, a), minus(d, c), minus(c, a)
    denominator = cross(u, v)
    if not denominator:
        return None
    t = Fraction(cross(offset, v), denominator)
    s = Fraction(cross(offset, u), denominator)
    if 0 < t < 1 and 0 < s < 1:
        return a[0] + t * u[0], a[1] + t * u[1]
    return None


def generic_polygon(n):
    """Choose convex rational geometry; independently reject coincident intersections."""
    rng = Random(197 + n)
    for attempt in range(1, 17):
        xs = sorted(rng.sample(range(1, 20000), 4 * n))
        polygon = [(x, x * x) for x in xs]
        crossings, locations, ambiguous = {}, set(), False
        for a in range(2 * n):
            for b in range(a + 1, 2 * n):
                for c in range(b + 1, 2 * n):
                    for d in range(c + 1, 2 * n):
                        point = segment_intersection(polygon[2*a], polygon[2*c], polygon[2*b], polygon[2*d])
                        require(point is not None, "Convex interleaving did not cross")
                        if point in locations:
                            ambiguous = True
                        locations.add(point)
                        crossings[((a, c), (b, d))] = point
        if not ambiguous:
            return polygon, crossings, attempt
    raise ValueError("No nondegenerate polygon within the fixed 16-attempt bound")


def angle_key(vector):
    """Exact quadrant/rational-slope order, independent of producer comparator."""
    x, y = vector
    if x > 0 and y >= 0:
        return 0, Fraction(y, x)
    if x <= 0 and y > 0:
        return 1, Fraction(-x, y)
    if x < 0 and y <= 0:
        return 2, Fraction(y, x)
    if x >= 0 and y < 0:
        return 3, Fraction(x, -y)
    raise ValueError("Zero direction")


def face_requirement(pairing, polygon, crossing_points):
    coords = list(polygon)
    paths = {edge: [2 * edge[0], 2 * edge[1]] for edge in pairing}
    k = 0
    for i, left in enumerate(pairing):
        for right in pairing[i+1:]:
            key = tuple(sorted((left, right)))
            point = crossing_points.get(key)
            if point is not None:
                require(point not in coords, "Degenerate chosen geometry")
                vertex = len(coords)
                coords.append(point)
                paths[left].append(vertex)
                paths[right].append(vertex)
                k += 1
    neighbors = [set() for _ in coords]
    matching_edges = set()

    def add(a, b, matching):
        require(b not in neighbors[a], "Unexpected overlapping edge")
        neighbors[a].add(b)
        neighbors[b].add(a)
        if matching:
            matching_edges.add(tuple(sorted((a, b))))

    for i in range(len(polygon)):
        add(i, (i + 1) % len(polygon), False)
    for vertices in paths.values():
        ordered = sorted(vertices, key=lambda v: coords[v][0])
        for a, b in zip(ordered, ordered[1:]):
            add(a, b, True)
    rotation = [sorted(ns, key=lambda other: angle_key(minus(coords[other], coords[v])))
                for v, ns in enumerate(neighbors)]
    unused = {(a, b) for a, ns in enumerate(neighbors) for b in ns}
    faces = []
    while unused:
        first = min(unused)
        directed, cursor = [], first
        while cursor not in directed:
            require(cursor in unused, "Face walk entered an earlier cycle")
            unused.remove(cursor)
            directed.append(cursor)
            a, b = cursor
            cursor = b, rotation[b][(rotation[b].index(a) - 1) % len(rotation[b])]
        require(cursor == first, "Face walk did not close at start")
        faces.append(directed)
    edges = sum(map(len, neighbors)) // 2
    require(len(coords) - edges + len(faces) == 2, "Planar Euler identity failed")
    # The polygon boundary is counterclockwise. Reverse boundary edge (1,0)
    # identifies the exterior independently of the producer's signed-area test.
    require(sum((1, 0) in face for face in faces) == 1, "Exterior face ambiguity")
    requirements = set()
    boundary_component_count = 0
    for face in faces:
        if (1, 0) in face:
            continue
        # Read actual connected components of M intersect boundary(cl R),
        # rather than consecutive leaf labels or consecutive mask runs.
        graph = {}
        for a, b in face:
            if tuple(sorted((a, b))) in matching_edges:
                graph.setdefault(a, set()).add(b)
                graph.setdefault(b, set()).add(a)
        pending = set(graph)
        while pending:
            todo = [pending.pop()]
            component = set(todo)
            while todo:
                vertex = todo.pop()
                newly = graph[vertex] & pending
                pending.difference_update(newly)
                component.update(newly)
                todo.extend(newly)
            boundary_component_count += 1
            endpoints = [v for v in component if len(graph[v]) == 1]
            if len(endpoints) != 2 or any(len(graph[v]) not in (1, 2) for v in component):
                return k, None, boundary_component_count
            if any(v >= len(polygon) or v % 2 for v in endpoints):
                return k, None, boundary_component_count
            requirements.add(tuple(sorted(v // 2 for v in endpoints)))
    return k, tuple(sorted(requirements)), boundary_component_count


def own_valid(word):
    if type(word) not in (list, tuple) or len(word) < 2 or len(word) > 10 or len(word) % 2:
        return False
    if any(type(x) is not int or x == 0 or abs(x) > 5 for x in word):
        return False
    if any(word[i] == word[i+2] and word[i] + word[i+1] == 0 for i in range(len(word)-2)):
        return False
    # Repeated adjacent cancellation, not the producer's stack reducer.
    reduced = list(word)
    while True:
        found = next((i for i in range(len(reduced)-1) if reduced[i] + reduced[i+1] == 0), None)
        if found is None:
            return not reduced
        del reduced[found:found+2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WORDS = [
    [1,-1], [1,-1,2,-2], [1,1,-1,-1], [1,-1,-1,1],
    [1,-1,2,-2,3,-3], [1,-1,-1,1,1,-1], [1,1,-1,2,-2,-1],
    [1,-1,-1,1,2,-2,-2,2], [1,-1,-1,1,1,-1,-1,1],
    [1,-1,2,-2,1,-1,3,-3,1,-1],
    [1,-1,-1,1,1,-1,-1,1,1,-1],
    [5,-5,4,-4,5,-5,3,-3,5,-5],
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--cells", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require(not args.out.exists(), "Refuse existing report")
    begin = time.perf_counter()
    catalogues, topology, per_pairing = {}, [], []
    # Complete independent geometry tables are computed before loading either producer.
    for n in range(1, 6):
        polygon, points, attempts = generic_polygon(n)
        rows = {}
        for pairing in perfect_involutions(2*n):
            rows[pairing] = face_requirement(pairing, polygon, points)
        require(len(rows) == prod(range(1, 2*n, 2)), "Independent pairing cardinality mismatch")
        catalogues[n] = rows
        topology.append({"intervals": n, "pairings": len(rows), "polygon_attempts": attempts,
                         "polygon": polygon, "face_admitted": sum(req is not None for _, req, _ in rows.values()),
                         "face_rejected": sum(req is None for _, req, _ in rows.values())})
    baseline = load("d_checked_baseline", args.baseline)
    cells = load("d_checked_X_cells", args.cells)
    disagreements = []
    for n, rows in catalogues.items():
        producer, rejected = baseline.catalogue(n)
        compact = {p: (k, req) for p, k, req in producer}
        for pairing, (k, requirements, components) in rows.items():
            expected = None if requirements is None else (k, requirements)
            actual = compact.get(pairing)
            matched = expected == actual
            record = {"intervals": n, "pairing": pairing, "crossings": k,
                      "face_requirements": requirements, "matching_boundary_components_examined": components,
                      "compact_matches_independent_faces": matched}
            per_pairing.append(record)
            if not matched:
                disagreements.append(record)
        require(rejected == sum(req is None for _, req, _ in rows.values()), "Cyclic rejection count differs")
    word_rows = []
    for word in WORDS:
        require(own_valid(word), "Independent selected word is not admissible")
        n = len(word)//2
        counts = [0] * n
        for _, (k, requirements, _) in catalogues[n].items():
            if requirements is not None and all(word[a] + word[b] == 0 for a,b in requirements):
                counts[k] += 1
        direct = baseline.certificate(word)
        characters = ''.join(chr(96 + abs(x)) if x > 0 else chr(64 + abs(x)) for x in word)
        x_counts, x_chi = cells.run(characters)
        chi = sum((-1)**i * count for i, count in enumerate(counts))
        word_rows.append({"word": word, "X_word": characters, "face_counts": counts, "euler": chi,
                          "PR20_counts": direct["cells"], "PR2_counts": [x_counts.get(i, 0) for i in range(n)],
                          "both_match_reference": counts == direct["cells"] == [x_counts.get(i,0) for i in range(n)] and chi == direct["euler"] == x_chi})
    report = {"schema": "director-d-X-independent-straight-chord-faces/1", "elapsed_seconds": time.perf_counter()-begin,
              "source_sha256": {str(path.name): hashlib.sha256(path.read_bytes()).hexdigest()
                                for path in [Path(__file__), args.baseline, args.cells]},
              "topology_counts": topology, "pairing_checks": len(per_pairing),
              "pairing_disagreements": disagreements, "word_checks": len(word_rows), "words": word_rows,
              "catalogue_API_calls": 5, "certificate_API_calls": len(WORDS), "X_run_API_calls": len(WORDS),
              "pairing_rows": per_pairing,
              "method": "Independent iterative involutions and generic exact rational straight-chord embedding; actual connected matching-edge components on face boundaries. No producer generator, cyclic-leaf predicate or word reducer used for reference computation.",
              "scope": "Finite straight-chord equivalence only. The same chord representation remains a shared mathematical assumption; arbitrary geometric isotopy-class completeness is not proved.",
              "source_exposure": "Published counterexample and PR20 rank-one word read before controls; no discovery or unseen-trial claim.",
              "new_model_inference_calls": 0}
    args.out.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    summary = {"pairing_checks": len(per_pairing), "pairing_disagreements": len(disagreements),
               "word_checks": len(word_rows), "all_words_match": all(row["both_match_reference"] for row in word_rows),
               "published_word_counts": word_rows[9]["face_counts"], "published_word_euler": word_rows[9]["euler"]}
    print(json.dumps(summary, sort_keys=True, indent=2))
    return 0 if not disagreements and summary["all_words_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
