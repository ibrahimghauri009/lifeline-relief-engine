# Prediction log | LIFELINE Phase 2 | Group 42

We wrote Part 1 before running a single timing experiment. Part 2 was added
after the experiments in `experiments/run_experiments.py` finished, and we did
not change any prediction after seeing the numbers. Both parts reached the
repository in the same commit, so the Git history does not show this order;
this note is the record of it.

How to read the predictions. On a log-log plot of time against input size, a
straight line with slope k means time grows like size^k. So "slope 1" means
doubling the input roughly doubles the time, and "slope 2" means it roughly
quadruples it. Python adds a large constant cost to every step, so we predict
slopes and which method wins, not exact milliseconds.

## Part 1: predictions (written before measuring)

| # | Module and comparison | Size we plot against | Predicted time behaviour | Predicted memory | Why we expect this |
|---|---|---|---|---|---|
| P1 | A. Knapsack DP vs greedy by value/kg | n crates (capacity grows with n, so W is about 40% of total weight) | DP slope close to 2 in n (because W grows with n, n·W grows like n²). Greedy slope close to 1. DP is 100 to 1,000 times slower on the largest case. | DP keeps one bit-row per crate: about n·W bytes, a few MB at n = 1,600. Greedy stays tiny. | DP fills an n by W table. Greedy only sorts. |
| P2 | A. Answer quality | per case | Greedy is below the optimum in many tier-S cases (Phase 1 counted 13 of 20) and falls to 22% of the optimum on trap 42-47. DP is never beaten. | | The trap was built so a 1 kg crate looks best but blocks the 20 kg one. |
| P3 | B. Dijkstra vs Bellman-Ford | V + E of the map after all closures | Dijkstra slope a little above 1. Bellman-Ford slope near 2 on the long chain of 42-48, but much flatter on bushy maps because it stops early once nothing changes. | Both O(V + E). | Bellman-Ford needs as many passes as the longest shortest path has roads. 42-48 has a path of about 1,650 roads. |
| P4 | B. BFS vs frontier scans | V + E | BFS slope 1. Frontier scans slope near 2 on 42-48 and close to 1 on small-diameter maps. | Both O(V + E). | Frontier scans do one full pass over all edges per level, and 42-48 has about 1,650 levels. |
| P5 | B. Trap 42-48 | | The fewest-roads route to location 1 costs at least 1.5 times the cheapest (Phase 1 measured 66 against 12). | | Built in. |
| P6 | C. Earliest finish vs value DP vs brute force | n windows | Earliest finish and the DP both slope about 1 (n log n). Brute force grows exponentially and is only run on tier S. Even there it is 10 to 1,000 times slower at n near 20. | All O(n). Brute force recursion depth up to n. | Sorting dominates both fast methods. |
| P7 | C. Value lost by earliest finish | per case | Earliest finish gets 50% to 90% of the best total value on most cases. | | It optimises count, not value. |
| P8 | D. Bucket queue vs binary heap | n alarms | Both slope about 1. Buckets 2 to 5 times faster on the largest cases. | Both O(n). | Ten buckets mean a fixed scan of at most 10 lists. The heap costs log n swaps per push and pop. |
| P9 | E. KMP vs naive scan | log length N (all six phrases together) | Both roughly slope 1 on normal logs (naive stops early at the first mismatch). On trap 42-49 naive is 3 to 10 times slower than KMP. | KMP O(m) extra, naive O(1). | Near-miss phrases make naive compare most of the phrase at many positions. |
| P10 | E. Edit DP vs grid Dijkstra | a·b (product of report lengths) | Both close to slope 1 in a·b. Dijkstra 3 to 10 times slower because of heap work on every cell. | DP stores the full table for the script: a·b cells. | Same grid, Dijkstra adds log factor and heap overhead. |
| P11 | E. Huffman vs fixed width (bits) | | Huffman saves about 5% on evenly spread logs and 40% or more on the outbreak logs where one symbol takes 25%+ of the log. | | Fixed width always spends 6 bits per symbol (38 symbols). |
| P12 | F. Kruskal vs dense Prim | V reachable locations | Kruskal slope a little above 1. Dense Prim slope 2. Prim slower by 10 to 100 times at V near 2,000. | Kruskal O(V + E), Prim O(V + E) for the road lists. | Road maps are sparse (E at most 3V), and dense Prim scans all V nodes per step. |
| P13 | G. Matrix chain DP vs greedy | n matrices | DP slope 3. Greedy slope 2. Greedy costs 1.1 to 3 times more multiplications than DP on most cases. | DP O(n²). | Interval DP has three nested loops. |
| P14 | G. Rod DP vs greedy | drum length L | DP slope 2. Greedy slope about 1. Greedy within 90% to 100% of the best price. | DP O(L). | Greedy keeps cutting the best price-per-metre piece, which is often near-optimal but not always. |
| P15 | H. DPLL vs enumeration (safety rules) | switches v (6 to 50) | Enumeration doubles with every extra switch and is only run up to 15 switches. DPLL stays in milliseconds on all cases because the planted assignment leaves many free choices. | DPLL O(v·m) per recursion level. | Unit propagation fixes many switches at once. |
| P16 | H. Subset-sum DP vs meet in the middle | n·R for DP, n for MITM | DP slope about 1 in n·R. MITM grows exponentially in n/2 and is only run up to n = 40, where DP wins. | DP O(R), MITM up to 2^(n/2) sums. | R is at most about 16,000, so n·R stays small. |
| P17 | H. Held-Karp vs nearest neighbour | sites n | Held-Karp grows like n²·2ⁿ: under 1 s up to 12 sites, a few seconds at 16. Nearest neighbour slope 2 and always fast. NN tours are 5% to 25% longer than optimal. | Held-Karp n·2ⁿ table entries (about 1M at 16 sites). | Exact DP over subsets. |
| P18 | H. Large tours (200+ sites) | | 2-opt improves the NN tour by 5% to 15% and stays within about 1.5 times the MST lower bound. | | |
| P19 | H. Bounded search vs subsets (sensor cover) | nodes | Bounded search finishes in milliseconds on every case, including 400-node graphs, because the degree rules force most nodes. Subset search is exponential and only run on tier S. | Search depth at most k. | Planted covers make high-degree nodes forced. |
| P20 | I. Closest pair: divide and conquer vs all pairs | sites n | D&C slope a bit above 1. All pairs slope 2. All pairs wins below about 50 to 100 points (less overhead). D&C wins clearly at 500 sites and above. | Both O(n). | Recursion overhead in Python is high. |
| P21 | I. Karatsuba vs schoolbook | digits d | Karatsuba slope about 1.6, schoolbook slope 2. Crossover somewhere around 1,000 to 3,000 digits. Karatsuba 2 to 4 times faster at 12,000 digits. | Karatsuba O(d) per level. | Classic result, plus our cutoff of 32 limbs (128 digits). |

## Part 2: what we measured, and why it differs

Numbers come from `results/comparison_tables.md`, `results/slopes.csv` and
`results/quality.csv` (one full run of `python -m experiments.run_experiments`).
Verdicts: **held** (inside our predicted range), **partly** (right direction,
wrong size), **wrong**.

| # | What we measured | Verdict | Why the measurement differs from the prediction |
|---|---|---|---|
| P1 | DP slope 2.71, greedy 1.11. DP is 540 times slower than greedy at 1,597 crates (653 ms vs 1.2 ms). DP peak memory 10.5 MB. | **partly** | Ratio held. Slope is steeper than 2 and memory is about 3 times our guess. At 1,597 crates the capacity is 6,669, so the table has 10.6 million cells; the bit-rows alone are 10.6 MB. Time per cell went from about 52 ns (n = 800, 1.4 M cells) to about 61 ns (n = 1,597, 10.6 M cells): once values pass 256, Python creates a new integer object for every successful update, and more crates means more successful updates. That extra per-cell cost bends the curve above slope 2. |
| P2 | Greedy below the optimum in 33 of 50 cases, 13 of the 20 tier-S cases. Worst ratio 0.22 on 42-47 (22 vs 100). | **held** | |
| P3 | Natural edge order: Dijkstra slope 1.02, Bellman-Ford slope 1.08, and Bellman-Ford is about as fast as Dijkstra (0.49 ms vs 0.55 ms on 42-48). With the same edges shuffled: slope 1.47 and 232 times slower than Dijkstra on 42-48. | **wrong, then explained** | We forgot that Bellman-Ford's number of passes depends on the edge order. Our generator numbers locations outward from HQ, so one pass in natural order relaxes the long chain of 42-48 from start to end and the early stop fires after 2 or 3 passes. Shuffling the same edges (seed 42) brings back the slow behaviour we predicted. We added the shuffled run to the experiments to show both. |
| P4 | BFS slope 1.07. Frontier scans slope 1.53 overall and 481 times slower than BFS on 42-48. | **held** | The overall slope sits below 2 because most maps have a short diameter; 42-48 alone shows the quadratic case. |
| P5 | On 42-48 the fewest-roads route to location 1 costs 66 and the cheapest costs 12 (5.5 times). Across all 150 targets the worst ratio is 6.6. | **held** | |
| P6 | Earliest finish slope 0.89, DP slope 1.31. Brute force at 20 windows is 505 times slower than earliest finish and 108 times slower than the DP. | **held** | The earliest-finish slope is under 1 because its smallest cases take a few microseconds, close to the fixed cost of a Python call. |
| P7 | Earliest finish reaches a median of 79% of the best value and 37% in the worst case. It is below the best value in 49 of 50 cases. | **partly** | The median is inside our range, the worst case is far below it. Coastal windows come in short overlapping clusters, so finishing early often means skipping the one valuable window in a cluster. |
| P8 | Both slope about 1 (1.06 and 1.24). Buckets 4.3 times faster in the median, 5.7 times at 2,811 alarms. | **held** (slightly better than predicted) | Bucket work is one append and at most ten list checks; every heap operation moves several Python tuples. |
| P9 | KMP slope 1.04, naive 1.08. Median ratio 1.04 on normal logs, 6.7 times on trap 42-49. | **held** | |
| P10 | DP slope 1.00. Grid Dijkstra slope 0.69. Dijkstra is 2.4 times slower in the median and only 1.5 times slower on the largest pair. | **partly** | We assumed Dijkstra visits every cell. The two reports differ only by a few replacements, so the cheapest paths hug the diagonal and Dijkstra stops after visiting a thin band of cells. Its work grows slower than a·b, which is why its slope is below 1. The DP always fills the full table. |
| P11 | Huffman uses 86% to 88% of the fixed-width bits on most logs (12% to 14% saving), 61% to 64% on the outbreak logs (36% to 39% saving) and 22% on trap 42-49 (78% saving). | **partly** | We guessed 5% for ordinary logs. The logs are not perfectly even: symbol counts vary enough to save about 0.8 bits per symbol over the 6-bit code. Outbreak logs landed just under our 40% guess. The near-miss trap is almost one repeated block, so a few symbols take nearly all the log. |
| P12 | Kruskal slope 1.09, dense Prim slope 1.96. Prim 22 times slower at 1,655 locations. | **held** | |
| P13 | DP slope 2.74, greedy slope 1.86. Greedy multiplications are 2.7 times the optimum in the median and 21.9 times in the worst case. Greedy is not optimal in 40 of 50 cases. | **partly** | Slopes held. Greedy quality is much worse than our 1.1 to 3 times range on long chains: grabbing the cheapest adjacent product early leaves big outer dimensions to be multiplied many times later. |
| P14 | DP slope 2.19, greedy 1.18. Greedy is optimal in 47 of 50 cases and never below 99.7%. | **held** | |
| P15 | DPLL under 4 ms on every case (49 switches max). Enumeration is 36 times slower at 15 switches and doubles with each switch. | **held** | |
| P16 | DP slope 1.79 against n (R also grows). Meet in the middle is faster than the DP below about 24 items (median ratio 0.33). From 26 items up it is slower in all but one case, by 1.6 to 5.1 times. | **partly** | We expected the DP to win everywhere MITM was run. For small n, 2^(n/2) is only a few hundred sums, while the DP still walks every sum up to R (thousands). The crossover sits around 24 to 26 items. |
| P17 | Held-Karp: 189 ms at 15 sites, 416 ms at 16 sites, 19 MB peak memory at 16 sites. NN tour is 8.7% longer than optimal in the median and 37% longer in the worst case. | **partly** | Held-Karp was about 10 times faster than our "a few seconds" guess at 16 sites, because we skip any (subset, end) state that cannot be reached. The worst NN tour is worse than our 25% bound: NN can strand a far site until the end. |
| P18 | 2-opt shortens the NN tour by 11% to 16% (ratio 0.845 median, 0.893 worst) and ends within 1.24 times the MST lower bound in the median, 1.26 at worst. | **held** | |
| P19 | Bounded search under 1 ms on every case, up to 189 sensor nodes. Subset search 10 times slower already at 14 nodes. | **held** | |
| P20 | D&C slope 1.07, all pairs slope 2.03. All pairs is faster up to 15 sites (about 2 times); D&C is 4 to 5 times faster at 200 to 250 sites and 174 times faster at 8,000 random sites. | **held** | The dataset has no sizes between 16 and 200 sites, so we can only say the crossover lies in that range. |
| P21 | Karatsuba slope 1.68, schoolbook 2.10. Below 128 digits they are the same code path (ratio about 1, timer noise). Karatsuba starts pulling ahead around 500 digits (1.2 to 1.7 times), is about 2.3 times faster near 2,000 digits and 5.2 times faster at 6,384 digits. | **held** | Our prediction talked about 12,000 digits; the real maximum is 6,384 because each number uses half of the crates (798 serials of 8 digits). |

### What we learned from the gaps

1. Constant factors in Python are large. Every comparison where the
   "better" algorithm has more bookkeeping (KMP, D&C, Karatsuba, the DP for
   rations) loses on small inputs. Asymptotic wins only show above a few
   hundred elements.
2. Worst-case bounds are about the worst case. Bellman-Ford and grid Dijkstra
   both ran far below their textbook bounds on our data because of how the data
   is shaped, and we had to construct the bad case (shuffled edges) on purpose.
3. Greedy baselines are often close but sometimes very wrong. Matrix-chain
   greedy and knapsack greedy have medians near 1 but worst cases of 21.9 times
   and 0.22. That is exactly why the primary algorithms are exact.
