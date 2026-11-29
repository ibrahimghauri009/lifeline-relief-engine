"""Time and memory experiments for every decision module.

For each comparison we run the primary algorithm and its baseline on the same
inputs, record wall-clock time and peak memory, check both give an answer of
the expected quality, and fit the growth slope on a log-log scale.

Inputs come from the 50 cases in cases.xlsx. Two comparisons also use a
growing input so the curve has more points:
  * A: prefixes of the 1,597 crates of case 42-46, capacity = 40% of their weight;
  * I: extra seeded random site sets of 1,000 to 8,000 points (seed 42).

Run from the project root:
    python -m experiments.run_experiments            # full run, about 5 to 10 minutes
    python -m experiments.run_experiments --quick    # fewer repeats, no memory pass

Writes results/results.csv, results/quality.csv, results/slopes.csv,
results/comparison_tables.md and results/plots/*.png.
"""

import argparse
import csv
import math
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.set_int_max_str_digits(0)

from src.loader import load_cases
from src.modules import (alarms, cables, chains, geometry, hard, inventory, radio, routes,
                         scheduling)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"


# ---------------------------------------------------------------- measuring
def timed(fn, args, repeats):
    """Median wall time in ms. Quick functions are repeated so the timer is not noise."""
    start = time.perf_counter()
    result = fn(*args)
    first = (time.perf_counter() - start) * 1000
    if first > 200 or repeats == 1:
        return first, result
    samples = [first]
    for _ in range(repeats - 1):
        start = time.perf_counter()
        fn(*args)
        samples.append((time.perf_counter() - start) * 1000)
    return statistics.median(samples), result


def peak_memory(fn, args):
    """Peak extra memory (KiB) Python allocates while fn runs."""
    tracemalloc.start()
    tracemalloc.reset_peak()
    fn(*args)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1024


# ---------------------------------------------------------------- the comparisons
def morning_map(case):
    """Day 0: every road open, so the whole network is in play."""
    return routes.build_graph(case.location_count, case.roads, case.penalties)


def all_phrases(fn):
    def run(log, phrases):
        return [fn(log, p) for p in phrases]
    return run


def knapsack_sweep(cases):
    crates = cases["42-46"].crates
    points = []
    for n in (25, 50, 100, 200, 400, 800, 1200, len(crates)):
        part = crates[:n]
        capacity = max(1, 4 * sum(c["weight"] for c in part) // 10)
        points.append((f"42-46[:{n}]", n, (part, capacity)))
    return points


def random_sites(n, seed=42):
    rng = random.Random(seed + n)
    pts = set()
    while len(pts) < n:
        pts.add((rng.randrange(1000), rng.randrange(1000)))
    return sorted(pts)


def comparisons(cases):
    """Each entry: id, module, title, x label, points, algorithms.
    points: (label, x, args). algorithms: (name, role, fn, limit on x or None)."""
    every = list(cases.values())
    small = [c for c in every if c.tier == "S"]
    return [
        ("A_knapsack", "A", "Knapsack DP vs greedy by value per kg", "crates n (capacity = 40% of weight)",
         knapsack_sweep(cases),
         [("knapsack DP", "primary", inventory.knapsack_dp, None),
          ("greedy by value/kg", "baseline", inventory.greedy_by_density, None)]),
        ("B_cheapest", "B", "Cheapest route: Dijkstra vs Bellman-Ford", "V + E of the day-0 map",
         [(c.case_id, len(morning_map(c)) + sum(map(len, morning_map(c))) // 2, (morning_map(c),)) for c in every],
         [("Dijkstra (own heap)", "primary", routes.dijkstra, None),
          ("Bellman-Ford", "baseline", routes.bellman_ford, None),
          ("Bellman-Ford, edges shuffled", "baseline", _bf_shuffled, None)]),
        ("B_fewest", "B", "Fewest roads: BFS vs frontier scans", "V + E of the day-0 map",
         [(c.case_id, len(morning_map(c)) + sum(map(len, morning_map(c))) // 2, (morning_map(c),)) for c in every],
         [("BFS", "primary", routes.bfs, None),
          ("frontier scans", "baseline", routes.frontier_scans, None)]),
        ("C_windows", "C", "Rescue windows: fast methods vs brute force", "windows n",
         [(c.case_id, len(c.windows), (c.windows,)) for c in every],
         [("earliest finish (count)", "primary", scheduling.earliest_finish, None),
          ("weighted DP (value)", "primary", scheduling.max_value_dp, None),
          ("brute force (count + value)", "baseline", scheduling.brute_force, 22)]),
        ("D_alarms", "D", "Alarm queue: ten buckets vs binary heap", "alarms n",
         [(c.case_id, len(c.incidents), (c.incidents,)) for c in every],
         [("bucket queue", "primary", alarms.release_with_buckets, None),
          ("binary heap", "baseline", alarms.release_with_heap, None)]),
        ("E_search", "E", "Phrase search: KMP vs naive scan (all six phrases)", "log length N (symbols)",
         [(c.case_id, len(c.radio_log), (c.radio_log, [p for _, p, _ in c.radio_patterns])) for c in every],
         [("KMP", "primary", all_phrases(radio.kmp_search), None),
          ("naive scan", "baseline", all_phrases(radio.naive_search), None)]),
        ("E_edit", "E", "Report comparison: edit DP vs grid Dijkstra", "a x b (report length product)",
         [(c.case_id, len(c.reports[0]) * len(c.reports[1]), c.reports) for c in every],
         [("edit-distance DP + script", "primary", radio.edit_distance, None),
          ("grid Dijkstra", "baseline", radio.edit_distance_dijkstra, None)]),
        ("E_code", "E", "Compact transmission: Huffman vs fixed width", "log length N (symbols)",
         [(c.case_id, len(c.radio_log), (c.radio_log,)) for c in every],
         [("Huffman", "primary", radio.huffman_code, None),
          ("fixed width (6 bits)", "baseline", radio.fixed_width_bits, None)]),
        ("F_cable", "F", "Cable plan: Kruskal vs dense Prim", "reachable locations V",
         [(c.case_id, len(n), (n, r)) for c in every
          for n, r in [cables.hq_component(c.location_count, c.roads)]],
         [("Kruskal (own union-find)", "primary", cables.kruskal, None),
          ("dense Prim", "baseline", cables.prim_dense, None)]),
        ("G_chain", "G", "Matrix chain: interval DP vs greedy", "matrices n",
         [(c.case_id, len(c.dims) - 1, (c.dims,)) for c in every],
         [("interval DP", "primary", chains.matrix_chain, None),
          ("cheapest-pair greedy", "baseline", chains.chain_greedy, None)]),
        ("G_rod", "G", "Drum cutting: rod DP vs greedy", "drum length L",
         [(c.case_id, len(c.drum_prices), (c.drum_prices,)) for c in every],
         [("rod-cutting DP", "primary", chains.rod_cutting, None),
          ("best price-per-metre greedy", "baseline", chains.rod_greedy, None)]),
        ("H_sat", "H", "Safety rules: DPLL vs enumeration", "switches v",
         [(c.case_id, c.info["safety_vars"], (c.safety_rules, c.info["safety_vars"])) for c in every],
         [("DPLL", "primary", hard.dpll, None),
          ("enumerate all 2^v", "baseline", hard.sat_brute, 15)]),
        ("H_rations", "H", "Rations: subset-sum DP vs meet in the middle", "items n",
         [(c.case_id, len(c.ration_values), (c.ration_values, c.info["rations_target"])) for c in every],
         [("subset-sum DP", "primary", hard.subset_sum, None),
          ("meet in the middle", "baseline", hard.subset_sum_mitm, 40)]),
        ("H_tour", "H", "Tour: Held-Karp vs nearest neighbour", "sites n",
         [(c.case_id, len(c.sites), (c.sites,)) for c in every],
         [("Held-Karp (exact)", "primary", hard.held_karp, 16),
          ("nearest neighbour then 2-opt", "primary", _nn_two_opt, None),
          ("nearest neighbour", "baseline", hard.nearest_neighbour, None)]),
        ("H_cover", "H", "Sensor cover: bounded search vs subsets", "sensor nodes",
         [(c.case_id, c.info["sensor_nodes"], (c.sensor_edges, c.info["sensor_k"], c.info["sensor_nodes"]))
          for c in every],
         [("bounded search (k from case)", "primary", _cover_search, None),
          ("all subsets by size", "baseline", _cover_brute, 14)]),
        ("I_closest", "I", "Closest sites: divide and conquer vs all pairs", "sites n",
         [(c.case_id, len(c.sites), (c.sites,)) for c in every]
         + [(f"random{n}", n, (random_sites(n),)) for n in (1000, 2000, 4000, 8000)],
         [("divide and conquer", "primary", geometry.closest_pair, None),
          ("all pairs", "baseline", geometry.closest_pair_brute, None)]),
        ("I_multiply", "I", "Checksum product: Karatsuba vs schoolbook", "digits of each number",
         [(c.case_id, len(geometry.serial_numbers(c.crates)[0]),
           tuple(geometry.to_limbs(s) for s in geometry.serial_numbers(c.crates))) for c in every],
         [("Karatsuba", "primary", geometry.karatsuba, None),
          ("schoolbook", "baseline", geometry.schoolbook, None)]),
    ]


def _bf_shuffled(adj):
    return routes.bellman_ford(adj, shuffle_seed=42)


def _nn_two_opt(points):
    length, order = hard.nearest_neighbour(points)
    return hard.two_opt(points, order, time_budget=5.0)


def _cover_search(edges, k, nodes):
    return hard.vertex_cover_at_most(edges, k)


def _cover_brute(edges, k, nodes):
    return hard.cover_brute(edges, nodes)


# ---------------------------------------------------------------- answer quality
def quality_rows(cases):
    rows = []
    for c in cases.values():
        cap = c.info["capacity"]
        best = inventory.knapsack_dp(c.crates, cap)[0]
        rows.append((c.case_id, "A", "greedy value / optimum", inventory.greedy_by_density(c.crates, cap)[0], best))
        _, ef_value, _ = scheduling.earliest_finish(c.windows)
        rows.append((c.case_id, "C", "earliest-finish value / best value", ef_value, scheduling.max_value_dp(c.windows)[0]))
        dp_cost = chains.matrix_chain(c.dims)[0]
        rows.append((c.case_id, "G", "greedy multiplications / optimum", chains.chain_greedy(c.dims)[0], dp_cost))
        rows.append((c.case_id, "G", "greedy drum price / optimum", chains.rod_greedy(c.drum_prices)[0],
                     chains.rod_cutting(c.drum_prices)[0]))
        _, bits = radio.huffman_code(c.radio_log)
        rows.append((c.case_id, "E", "Huffman bits / fixed-width bits", bits, radio.fixed_width_bits(c.radio_log)[1]))
        adj = routes.build_graph(c.location_count, c.roads, c.penalties)
        for t, plan in routes.plan_routes(adj, c.targets)["targets"].items():
            rows.append((c.case_id, "B", f"fewest-roads cost / cheapest cost (target {t})",
                         plan["fewest_roads_cost"], plan["cheapest_cost"]))
        nn = hard.nearest_neighbour(c.sites)[0]
        if len(c.sites) <= 16:
            rows.append((c.case_id, "H", "nearest-neighbour tour / optimal tour", nn, hard.held_karp(c.sites)[0]))
        else:
            improved = _nn_two_opt(c.sites)[0]
            rows.append((c.case_id, "H", "2-opt tour / nearest-neighbour tour", improved, nn))
            rows.append((c.case_id, "H", "2-opt tour / MST lower bound", improved, hard.mst_lower_bound(c.sites)))
    return [{"case_id": cid, "module": m, "measure": what, "value": a, "reference": b,
             "ratio": round(a / b, 4) if b else ""} for cid, m, what, a, b in rows]


# ---------------------------------------------------------------- slopes and output
def fit_slope(points):
    """Least-squares slope of log(time) against log(x), ignoring sub-0.05 ms noise."""
    pts = [(math.log(x), math.log(t)) for x, t in points if x > 0 and t >= 0.05]
    if len(pts) < 4:
        return None
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    var = sum((p[0] - mx) ** 2 for p in pts)
    if var == 0:
        return None
    return sum((p[0] - mx) * (p[1] - my) for p in pts) / var


def run(quick=False, memory=True):
    cases = load_cases(ROOT / "cases.xlsx")
    OUT.mkdir(exist_ok=True)
    (OUT / "plots").mkdir(exist_ok=True)
    repeats = 3 if quick else 5
    rows = []
    for exp_id, module, title, xlabel, points, algorithms in comparisons(cases):
        print(f"{exp_id}: {title}", flush=True)
        for name, role, fn, limit in algorithms:
            for label, x, args in points:
                if limit is not None and x > limit:
                    continue
                ms, _ = timed(fn, args, repeats)
                kib = peak_memory(fn, args) if memory else ""
                rows.append({"experiment": exp_id, "module": module, "algorithm": name, "role": role,
                             "input": label, "size": x, "time_ms": round(ms, 4),
                             "peak_kib": round(kib, 1) if kib != "" else ""})
    write_csv(OUT / "results.csv", rows)
    quality = quality_rows(cases)
    write_csv(OUT / "quality.csv", quality)
    slopes = slope_table(rows)
    write_csv(OUT / "slopes.csv", slopes)
    write_tables(rows, slopes, quality)
    from experiments import plots
    plots.draw_all(rows, quality, OUT / "plots", {c[0]: (c[2], c[3]) for c in comparisons_meta()})
    print("done")


def comparisons_meta():
    """Titles and axis labels without building inputs (used by plots)."""
    return [(e[0], e[1], e[2], e[3]) for e in _META]


def slope_table(rows):
    out = []
    groups = {}
    for r in rows:
        groups.setdefault((r["experiment"], r["algorithm"], r["role"]), []).append(r)
    for (exp_id, name, role), rs in groups.items():
        slope = fit_slope([(r["size"], r["time_ms"]) for r in rs])
        largest = max(rs, key=lambda r: r["size"])
        out.append({"experiment": exp_id, "algorithm": name, "role": role, "points": len(rs),
                    "fitted_slope": round(slope, 2) if slope is not None else "too fast to fit",
                    "largest_size": largest["size"], "time_at_largest_ms": largest["time_ms"],
                    "peak_kib_at_largest": largest["peak_kib"]})
    return out


def write_csv(path, rows):
    fields = []
    for r in rows:
        fields += [k for k in r if k not in fields]
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_tables(rows, slopes, quality):
    lines = ["# Comparison tables", "",
             "Generated by `python -m experiments.run_experiments`. Times are medians in milliseconds",
             "on one machine; compare them with each other, not with other machines.", "",
             "## Growth and cost at the largest input", "",
             "| Comparison | Algorithm | Role | Points | Fitted slope | Largest size | Time there (ms) | Peak memory there (KiB) |",
             "|---|---|---|---|---|---|---|---|"]
    for s in slopes:
        lines.append(f"| {s['experiment']} | {s['algorithm']} | {s['role']} | {s['points']} | {s['fitted_slope']} | "
                     f"{s['largest_size']} | {s['time_at_largest_ms']} | {s['peak_kib_at_largest']} |")
    lines += ["", "## Speed-up of the primary over the baseline on shared inputs", "",
              "Each number is baseline time divided by primary time. Above 1 the primary is faster;",
             "below 1 the baseline is faster (expected when the baseline is a quick greedy that",
             "can give a worse answer). Huffman vs fixed width is left out: fixed width is one",
             "multiplication, so that comparison is about bits, not time (see the quality table).", "",
             "| Comparison | Primary | Baseline | Shared inputs | Median ratio | Ratio at largest shared input |",
              "|---|---|---|---|---|---|"]
    by_exp = {}
    for r in rows:
        by_exp.setdefault(r["experiment"], []).append(r)
    for exp_id, rs in by_exp.items():
        if exp_id == "E_code":
            continue
        prim = [a for a in dict.fromkeys(r["algorithm"] for r in rs if r["role"] == "primary")]
        base = [a for a in dict.fromkeys(r["algorithm"] for r in rs if r["role"] == "baseline")]
        for p in prim:
            for b in base:
                tp = {r["input"]: r for r in rs if r["algorithm"] == p}
                tb = {r["input"]: r for r in rs if r["algorithm"] == b}
                shared = [k for k in tp if k in tb and tp[k]["time_ms"] > 0]
                if not shared:
                    continue
                ratios = [tb[k]["time_ms"] / tp[k]["time_ms"] for k in shared]
                big = max(shared, key=lambda k: tp[k]["size"])
                lines.append(f"| {exp_id} | {p} | {b} | {len(shared)} | {statistics.median(ratios):.3g}x | "
                             f"{tb[big]['time_ms'] / tp[big]['time_ms']:.3g}x (size {tp[big]['size']}) |")
    lines += ["", "## Answer quality of the baselines", "",
              "| Module | Measure | Cases | Worst ratio | Median ratio | Cases where the ratio is not exactly 1 |",
              "|---|---|---|---|---|---|"]
    groups = {}
    for q in quality:
        key = q["measure"].split(" (target")[0]
        groups.setdefault((q["module"], key), []).append(q["ratio"])
    for (module, measure), ratios in groups.items():
        ratios = [r for r in ratios if r != ""]
        higher_is_worse = "multiplications" in measure or "fewest-roads" in measure or "/ optimal tour" in measure \
            or "Huffman" in measure or "lower bound" in measure or "2-opt tour /" in measure
        worst = max(ratios) if higher_is_worse else min(ratios)
        not_opt = sum(1 for r in ratios if r != 1)
        lines.append(f"| {module} | {measure} | {len(ratios)} | {worst:.3f} | {statistics.median(ratios):.3f} | {not_opt} |")
    (OUT / "comparison_tables.md").write_text("\n".join(lines) + "\n")


_META = [
    ("A_knapsack", "A", "Knapsack DP vs greedy by value per kg", "crates n (capacity = 40% of weight)"),
    ("B_cheapest", "B", "Cheapest route: Dijkstra vs Bellman-Ford", "V + E of the day-0 map"),
    ("B_fewest", "B", "Fewest roads: BFS vs frontier scans", "V + E of the day-0 map"),
    ("C_windows", "C", "Rescue windows: fast methods vs brute force", "windows n"),
    ("D_alarms", "D", "Alarm queue: ten buckets vs binary heap", "alarms n"),
    ("E_search", "E", "Phrase search: KMP vs naive scan (all six phrases)", "log length N (symbols)"),
    ("E_edit", "E", "Report comparison: edit DP vs grid Dijkstra", "a x b (report length product)"),
    ("E_code", "E", "Compact transmission: Huffman vs fixed width", "log length N (symbols)"),
    ("F_cable", "F", "Cable plan: Kruskal vs dense Prim", "reachable locations V"),
    ("G_chain", "G", "Matrix chain: interval DP vs greedy", "matrices n"),
    ("G_rod", "G", "Drum cutting: rod DP vs greedy", "drum length L"),
    ("H_sat", "H", "Safety rules: DPLL vs enumeration", "switches v"),
    ("H_rations", "H", "Rations: subset-sum DP vs meet in the middle", "items n"),
    ("H_tour", "H", "Tour: Held-Karp vs nearest neighbour", "sites n"),
    ("H_cover", "H", "Sensor cover: bounded search vs subsets", "sensor nodes"),
    ("I_closest", "I", "Closest sites: divide and conquer vs all pairs", "sites n"),
    ("I_multiply", "I", "Checksum product: Karatsuba vs schoolbook", "digits of each number"),
]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the LIFELINE time and memory experiments.")
    parser.add_argument("--quick", action="store_true", help="fewer repeats and no memory pass")
    args = parser.parse_args()
    run(quick=args.quick, memory=not args.quick)
