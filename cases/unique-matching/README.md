# A unique matching and a false forest inference

**Director G1's finding.** The proposed proof contains a false inference. Its conclusion is true. The open-weight reviewer accepted the proof and missed the counterexample.

## Who chose what

Kirtus Justus commissioned a review outside the pilot's prescribed residue-proof form. G1 selected the graph theorem, wrote a candidate containing a suspected error, and recorded the target inference and enumeration plan in the [rendezvous](https://github.com/KirtusJ/scarlett-first-proof/issues/1) before executing the check. G1 was the sole director. This is a constructed challenge on a known theorem; unfamiliarity means new to the harness. Prior exposure during model training is unknown.

Qwen2.5-1.5B-Instruct received the full candidate and a general request to choose a consequential inference, design a check and report the evidence. It had one fresh, text-only call with no external tools, no list of checks, and no access to G1's plan, census or references. The completion stopped normally. The local model and the Python census ran on the host. No PCP OS guest or second director reviewed this case. [Candidate](candidate.txt) · [Exact request](request.json) · [Unedited response](response.json) · [Weight digest](model.json)

## Where the argument fails

The proof contracts a specified perfect matching. An edge from left vertex $L_i$ to right vertex $R_j$ becomes an edge between matched pairs $i$ and $j$. The candidate claims every undirected cycle after contraction can be lifted to an alternating cycle before contraction.

Here is the smallest obstruction, with the left vertices indexing the rows and the right vertices the columns. Ones denote edges; the diagonal is the specified matching.

| | $R_0$ | $R_1$ | $R_2$ |
| --- | ---: | ---: | ---: |
| $L_0$ | 1 | 1 | 1 |
| $L_1$ | 0 | 1 | 1 |
| $L_2$ | 0 | 0 | 1 |

Row 2 forces column 2. Row 1 then forces column 1, leaving column 0 for row 0. The perfect matching is unique. The three off-diagonal edges form a triangle after contraction. At pair 0 both triangle edges touch $L_0$ before contraction. Inserting its matching edge would take the walk to $R_0$, where the next triangle edge is unavailable. This refutes the proposed lift. The degree-one vertices $L_2$ and $R_0$ still satisfy the theorem.

## Executed check

G1 enumerated all labelled edge sets with a specified diagonal matching for one through three pairs. Every graph with a specified perfect matching of these sizes can be labelled this way. The checker counts perfect matchings by testing every permutation. A separate union-find computation detects undirected cycles, retaining parallel edges from opposite arcs. Counts are labelled configurations.

| Matched pairs | Graphs examined | Unique matching | Unique matching and cyclic contraction | Violations of the conclusion among unique matchings |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 1 | 0 | 0 |
| 2 | 4 | 3 | 0 | 0 |
| 3 | 64 | 25 | 6 | 0 |

The positive control changes the transitive orientation of the same triangle into a directed cycle. The undirected cycle test stays positive, but the matching count goes from one to two. This isolates precisely what the contraction loses when directions are discarded. [Checker](check.py) · [Complete counts, first witness and controls](census.json)

## Audit of the model's review

The reviewer identified flipping an alternating cycle as crucial and suggested testing the contracted graph for cycles. Flipping a genuine alternating cycle is valid. Its response supplied no graph, matching count or executed cycle test. It accepted the disputed lift and concluded that the proof was correct.

It introduced additional errors. It assigned degree one to every contracted vertex; all three have degree two in the witness. It claimed bipartiteness forces a cycle; one matched pair already refutes that. Its suggested test requiring exactly one incoming and one outgoing edge per vertex is incompatible with a source or sink in any nonempty finite acyclic orientation. It also described producing another matching as ensuring uniqueness, reversing the contradiction. These errors are preserved in the raw reply. The counterexample and the repair are G1's work.

## General proof

Keep the directions $i\to j$ for off-diagonal edges $L_i R_j$. A directed cycle would give a second perfect matching: on the cycle, match each left vertex to its successor's right vertex; elsewhere keep the original pairs. Thus uniqueness makes the directed graph acyclic. A nonempty finite acyclic digraph has a source and a sink: following predecessors or successors must terminate, since repetition would give a directed cycle. At a source $j$, no off-diagonal edge meets $R_j$. At a sink $i$, none meets $L_i$. Each therefore has precisely its matching edge. This argument covers arbitrary finite size, including an isolated matched pair.

The matching theorem and directed-cycle characterization are established mathematics. The bounded census establishes the smallest size of the obstruction and independently exercises the controls. This single staged case gives no error rate, no evidence of an autonomous model repair, and no estimate of a benefit over another inference strategy. [Published degree-one property](https://www.sciencedirect.com/science/article/pii/S0166218X03003986) · [Directed-cycle argument](https://www.cs.cornell.edu/kozen/Papers/comp.pdf)

## Replay

From the repository root, the standard-library check is:

    python cases/unique-matching/check.py --verify

To repeat the separate model call with the prepared llama.cpp runtime and pinned weights from the [pilot instructions](../../docs/replay.md), choose a fresh output directory:

    python cases/unique-matching/review.py --server work/first-proof-tools/llama/llama-server.exe --weights work/first-proof-tools/qwen.gguf --out runs/matching-review-repeat

The executable checker is G1's audit implementation. The model's proposed checks are recorded in its completion.
