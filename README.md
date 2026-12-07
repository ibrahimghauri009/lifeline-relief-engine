# LIFELINE: Algorithmic Relief-Command Engine

Course project for Design and Analysis of Algorithms, FAST-NUCES Islamabad (Fall 2026),
built by a team of three: **Ali Haroon**, **Ibrahim Ghauri** and **Measam**. Group 42, seed 42.

A disaster-relief engine that plays 50 generated cases day by day and solves nine decision
problems, each with a primary algorithm and a baseline we measured it against. Heaps,
union-find and big-number multiplication are our own code; 218 tests pass.

| Result | Primary vs baseline |
|---|---|
| Cable plan on 1,655 locations | Kruskal **22x faster** than dense Prim |
| Phrase search on the adversarial "near-miss" log | KMP **6.7x faster** than naive scan |
| Closest pair at 8,000 sites | Divide and conquer **174x faster** than all pairs |
| Cargo on the trap case | Greedy by value/kg reaches only **22%** of the DP optimum |
| Cheapest route with shuffled edges | Bellman-Ford **232x slower** than Dijkstra |

<p>
<img src="results/plots/09_F_cable.png" width="32%" alt="Kruskal vs dense Prim, time against size on a log-log scale">
<img src="results/plots/06_E_search.png" width="32%" alt="KMP vs naive scan, time against log length on a log-log scale">
<img src="results/plots/18_quality.png" width="32%" alt="Answer quality of each baseline relative to the primary over 50 cases">
</p>

Every number above comes from `results/` and can be regenerated with the commands below.
Predicted growth rates were written down before measuring; see `prediction_log.md`.

Phase 1 built the 50-case world (`cases.xlsx`), its generator and its
validator. Phase 2, in this repository, solves it: nine decision modules (A to I),
each with a primary algorithm and a baseline, joined into one engine that plays
every case day by day, plus tests, time and memory experiments, a prediction
log and a final report.

## Setup

Python 3.10 or later (we used 3.12). From the project root:

    python -m pip install -r requirements.txt

Dependencies: `openpyxl` (reads and writes Excel), `matplotlib` (plots only),
`pytest` (tests only) and `reportlab` (only to lay out the report PDF). No library performs a core algorithm. Heaps,
union-find, sorting for Kruskal, big-number multiplication and every solver are
our own code in `src/`. Python's built-in big integers appear only in the tests,
to check our multiplication.

## Run commands

    python -m src.coordinator                 # run the engine on all 50 cases (about 20 s)
    python -m pytest -q tests                 # 218 tests (about 15 s)
    python -m experiments.run_experiments     # time and memory experiments (about 5 min)
    python docs/build_report.py               # rebuild report.pdf from results/

    # Phase 1 tools, unchanged
    python -m generator.generate --seed 42 --output cases.xlsx
    python -m validator.validate cases.xlsx --seed 42

`python -m src.coordinator --cases 0 4 47` runs chosen cases only.
`python -m experiments.run_experiments --quick` skips the memory pass (about 30 s).
Timings depend on the machine; slopes and winners should not.

## What is where

| Path | What it holds |
|---|---|
| `src/loader.py` | Data loader: reads `cases.xlsx` into one `Case` object per case |
| `src/validation.py` | Validation layer: reruns the Phase 1 validator (V1 to V8) on the workbook, and checks each case before any module sees it |
| `src/structures.py` | Our binary heap and union-find |
| `src/modules/` | Decision modules A to I (one file each, primary and baseline side by side) |
| `src/coordinator.py` | Campaign coordinator: the day-by-day engine |
| `tests/` | Unit, reference, integration and fault-injection tests |
| `experiments/` | Experiment runner and plotting code |
| `results/` | `results.csv`, `quality.csv`, `slopes.csv`, `comparison_tables.md`, `campaign_summary.csv`, `plots/`, `sample_outputs/` |
| `prediction_log.md` | Predictions written before measuring, then measurements and an explanation of each gap |
| `report.pdf` | Final project report (built by `docs/build_report.py`) |
| `generator/`, `validator/`, `schema.py` | Phase 1 generator, validator and schema, unchanged |

## How the engine works

For each case the coordinator first runs the validation layer. A case that fails
is reported as rejected and never solved. Then it plays the campaign:

* **Day 0** is the morning before any closure. On **day d** the roads of waves
  1 to d are closed.
* Each day it loads the truck (A) with crates that have not expired by hour 24·d,
  routes from HQ to the three targets on that day's map (B), and lays cable over
  the locations still reachable from HQ (F).
* Once per case it answers C (windows), D (alarm queue), E (radio), G (chains
  and cuts), H (hard planning questions) and I (nearest sites and checksum).

The output is `results/campaign_summary.csv` (one row per case per day) and
full JSON answers for five sample cases in `results/sample_outputs/`.

## Problem definitions, choices and recommendations

n, m, V, E, W follow the Phase 1 proposal. "Recommendation (Problem N)" is what
we would deploy for that decision, based on our measurements.

**A. Relief inventory.** Given n crates with integer weight and value and a
capacity W, choose crates of total weight at most W with the largest total
value (0/1 knapsack). Primary: DP over capacities, O(nW) time and O(nW) bits to
list the crates. Baseline: greedy by value per kg, O(n log n).
*Recommendation (Problem A):* use the DP. Greedy was not optimal in 33 of 50
cases and reached only 22% of the best value on trap 42-47. The DP took 0.65 s
and 10.5 MB on the largest case, which is fine for a daily decision. Only for
capacities in the hundreds of thousands would we switch to greedy and accept the
risk.

**B. Route planning.** On today's map (closed roads removed) with step cost
minutes(u, v) + penalty(v), find the cheapest route from HQ to each target and
its cost, or report no route, plus the reachable set and a fewest-roads route.
Primary: Dijkstra with our heap, O((V + E) log V), and BFS, O(V + E).
Baselines: Bellman-Ford, O(VE), and repeated frontier scans, O(VE).
*Recommendation (Problem B):* Dijkstra for cost, BFS for reachability and
fewest roads. Bellman-Ford only looked fast because our edge list happens to run
outward from HQ. With the same edges shuffled it was 232 times slower on 42-48.
Never use the fewest-roads route as the cost route: on 42-48 it costs 5.5 times
more.

**C. Rescue scheduling.** Given n windows [start, finish) with values, choose
pairwise compatible windows (touching allowed) with the most windows, or the
most total value. Primary: earliest finish first for count, weighted-interval
DP with binary search for value, both O(n log n). Baseline: brute force over
subsets, O(n·2ⁿ) (tier S only), and earliest finish as a value baseline.
*Recommendation (Problem C):* run both primaries and let command pick the goal.
If value matters, never use earliest finish for it: it lost value in 49 of 50
cases and fell to 37% of the best.

**D. Emergency queue.** Alarms arrive at ticks; answer one per tick, the most
urgent present (ties: earlier arrival, then lower id), and drain the backlog
after the last arrival. Primary: ten FIFO buckets, O(n + T). Baseline: our
binary heap, O(n log n + T).
*Recommendation (Problem D):* buckets, 5.7 times faster at 2,811 alarms with the
same order. Switch to the heap only if priorities stop being a small fixed range.

**E. Radio logs.** (1) Every start position of a phrase in a log of N symbols,
overlaps included. (2) The fewest insertions, deletions and replacements turning
report a into report b, with the edit script. (3) A prefix-free binary code of
minimum total length. Primary: KMP O(N + m); edit DP O(ab); Huffman
O(N + s log s). Baselines: naive scan O(Nm); Dijkstra on the edit grid;
fixed 6-bit code.
*Recommendation (Problem E):* KMP for search (6.7 times faster on the near-miss
trap, never slower beyond noise); the DP for edits because it also gives the
script; Huffman for transmission (12% to 14% fewer bits on ordinary logs, 36% to
39% on outbreak logs, 78% on the repeated beacon log).

**F. Network planning.** Lay cable along roads so all locations reachable from
HQ are linked at minimum total cable cost (minimum spanning tree of the HQ
component). Primary: Kruskal with our union-find, O(E log E). Baseline: dense
Prim, O(V²).
*Recommendation (Problem F):* Kruskal; our road maps are sparse and Prim was 22
times slower at 1,655 locations. Dense Prim only makes sense for near-complete
graphs.

**G. Chains and cuts.** (1) Bracket a chain of n matrices for the fewest scalar
multiplications. (2) Cut a drum of length L for the highest total price.
Primary: interval DP O(n³); rod DP O(L²). Baselines: cheapest-adjacent-pair
greedy; best-price-per-metre greedy.
*Recommendation (Problem G):* always the chain DP: 113 ms at 181 matrices, while
the greedy bracketing cost up to 21.9 times more multiplications. For drums the
greedy was optimal in 47 of 50 cases and within 0.3% otherwise, so it is a safe
fast fallback if L grows into the tens of thousands; at our sizes use the DP.

**H. Hard planning questions** (all NP-hard in general).
(1) Safety rules (3-SAT on v switches, m rules): DPLL vs enumeration.
(2) Rations (subset sum to target R): DP O(nR) vs meet in the middle.
(3) Shortest closed tour through all sites: Held-Karp O(n²·2ⁿ) up to 16 sites;
above that nearest neighbour then 2-opt, reported with an MST lower bound;
baseline nearest neighbour.
(4) Sensor cover of at most k nodes: bounded search tree O(2ᵏ(V + E)) with
reduction rules vs subsets by size.
*Recommendation (Problem H):* DPLL (under 4 ms everywhere); subset-sum DP (meet
in the middle only for very small item counts, under about 24); Held-Karp up to
16 sites (0.4 s), and above that 2-opt with the lower bound printed so nobody
mistakes it for optimal (within 1.26 times the bound on every large case);
bounded search for covers (under 1 ms on every case).

**I. Nearest sites and checksums.** (1) The two sites at minimum squared
distance. (2) The product of two long numbers built from the serials: in crate
order, the first half of the serials joined form X, the second half form Y (our
reading of the brief). Primary: divide and conquer O(n log n); Karatsuba
O(d^1.585) on base-10,000 limbs. Baselines: all pairs O(n²); schoolbook O(d²).
*Recommendation (Problem I):* all pairs below about 15 sites, divide and conquer
above (174 times faster at 8,000 sites). Karatsuba from a few hundred digits up
(5.2 times faster at 6,384 digits). Below 128 digits our Karatsuba already hands
over to schoolbook.

## Known limitations

* **Large tours are not proven optimal.** Above 16 sites we report a 2-opt tour
  and a lower bound, not an optimum. The gap is at most 26% of the bound on our cases.
* **Cover search has a budget.** The bounded search stops after 2 million search
  nodes and says "search budget exceeded" rather than hanging. No case needed it.
* **Day model is our choice.** The brief does not define days. We close one wave
  per day and spoil crates whose expiry hour is before 24·d. A different reading
  would change the daily cargo and route numbers, not the algorithms.
* **The checksum numbers are our construction.** The brief says only "built from
  the serials". We describe our rule above and in the code.
* **Times are from one machine in pure Python.** Absolute times will
  differ on other machines; the slopes and the winners should not.
* **Memory is measured with `tracemalloc`.** It counts Python allocations during
  a call, including the answer lists (that is why phrase search memory jumps on
  logs with many matches), and does not see interpreter overhead.
* **Brute-force baselines are capped** (windows up to 22, switches up to 15,
  sensor nodes up to 14, rations up to 40 items, Held-Karp up to 16 sites), so
  their curves only cover small inputs.

## Sources

1. Cormen, Leiserson, Rivest, Stein, *Introduction to Algorithms*, 3rd ed.:
   knapsack and rod cutting (ch. 15), matrix chain (15.2), edit distance
   (problem 15-5), Dijkstra and Bellman-Ford (ch. 24), Kruskal and Prim
   (ch. 23), Huffman (16.3), closest pair (33.4).
2. Kleinberg and Tardos, *Algorithm Design*: interval scheduling and weighted
   interval scheduling (4.1, 6.1), vertex cover by bounded search (10.1),
   Princeton slides by Kevin Wayne: https://www.cs.princeton.edu/~wayne/kleinberg-tardos/
3. Knuth, Morris, Pratt, "Fast pattern matching in strings", SIAM J. Computing, 1977;
   Princeton Algorithms 4th ed. KMP: https://algs4.cs.princeton.edu/53substring/
4. Held and Karp, "A dynamic programming approach to sequencing problems", 1962.
5. Davis, Logemann, Loveland, "A machine program for theorem-proving", 1962 (DPLL).
6. Karatsuba and Ofman, "Multiplication of many-digit numbers by automatic computers", 1962.
7. MIT OpenCourseWare 6.006: https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2008/

AI assistance: we used Claude (Anthropic) to write and review code and
documentation. Every result in `results/` was produced by running the code in
this repository, and we checked the answers against the Phase 1 claims and the
tests.

## Who did what

Phase 1 work is listed in `proposal.pdf`. In Phase 2 all three of us decided
the design together (the day model, which algorithms and baselines to compare,
what to measure) and reviewed and ran the results. The code and documents were
written with Claude (Anthropic) under our direction. We shared the commits:
Ali Haroon pushed the base and the decision modules, Ibrahim Ghauri the
coordinator, tests and prediction log, and Measam the experiments, results,
README and report. Each of us can explain every part of the project.
