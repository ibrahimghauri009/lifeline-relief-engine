"""Campaign coordinator: the LIFELINE relief-command engine.

For every case it:
1. checks the case with the validation layer (a bad case is reported, never solved);
2. plays the relief campaign day by day. Day 0 is the morning before any
   closure; on day d the roads of waves 1..d are closed. Each day the engine
     - loads the truck (A) with the crates that have not expired by hour 24*d,
     - routes from HQ to the three targets on that day's map (B),
     - plans cable over the locations still reachable from HQ (F);
3. answers the once-per-case questions: rescue windows (C), the alarm queue (D),
   the radio (E), chains and cuts (G), the hard planning questions (H) and the
   nearest sites and checksum (I).

Run:  python -m src.coordinator --workbook cases.xlsx --out results
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

from src.loader import load_cases
from src.validation import InvalidCase, check_case, check_workbook
from src.modules import (alarms, cables, chains, geometry, hard, inventory, radio, routes,
                         scheduling)

SAMPLE_CASES = ("42-00", "42-04", "42-25", "42-47", "42-48")


def run_day(case, day, closed):
    hour = 24 * day
    crates = inventory.usable_crates(case.crates, hour)
    value, loaded = inventory.knapsack_dp(crates, case.info["capacity"])
    adj = routes.build_graph(case.location_count, case.roads, case.penalties, closed)
    plan = routes.plan_routes(adj, case.targets)
    nodes, open_roads = cables.hq_component(case.location_count, case.roads, closed)
    cable_cost, cable_roads = cables.kruskal(nodes, open_roads)
    return {
        "day": day,
        "closed_roads": sorted(closed),
        "cargo": {"usable_crates": len(crates), "value": value, "crates": loaded,
                  "weight": sum(c["weight"] for c in crates if c["id"] in set(loaded))},
        "routes": {"reachable_count": len(plan["reachable"]), "targets": plan["targets"]},
        "cable": {"locations": len(nodes), "cost": cable_cost, "roads": cable_roads},
    }


def run_once(case):
    log = case.radio_log
    a, b = case.reports
    count, _, count_ids = scheduling.earliest_finish(case.windows)
    value, value_ids = scheduling.max_value_dp(case.windows)
    order = alarms.release_with_buckets(case.incidents)
    distance, script = radio.edit_distance(a, b)
    code, bits = radio.huffman_code(log)
    width, fixed_bits = radio.fixed_width_bits(log)
    chain_cost, brackets = chains.matrix_chain(case.dims)
    drum_value, pieces = chains.rod_cutting(case.drum_prices)
    switches = hard.dpll(case.safety_rules, case.info["safety_vars"])
    rations = hard.subset_sum(case.ration_values, case.info["rations_target"])
    tour = hard.plan_tour(case.sites)
    try:
        cover = hard.vertex_cover_at_most(case.sensor_edges, case.info["sensor_k"])
        cover_status = "found" if cover is not None else "none exists"
    except hard.SearchBudgetExceeded:
        cover, cover_status = None, "search budget exceeded"
    dist2, pair = geometry.closest_pair(case.sites)
    x, y = geometry.serial_numbers(case.crates)
    product = geometry.multiply_text(x, y)
    return {
        "windows": {"most_windows": count, "most_windows_ids": count_ids,
                    "best_value": value, "best_value_ids": value_ids},
        "alarms": {"released": len(order), "first_ten": order[:10],
                   **alarms.waiting_stats(case.incidents, order)},
        "radio": {"phrases": {p: kmp_positions(log, p) for _, p, _ in case.radio_patterns},
                  "edit_distance": distance,
                  "edit_script": [s for s in script if s[0] != "keep"],
                  "huffman_bits": bits, "fixed_width_bits": fixed_bits,
                  "huffman_code": dict(sorted(code.items()))},
        "chains": {"chain_cost": chain_cost, "bracketing": brackets,
                   "drum_value": drum_value, "drum_pieces": pieces},
        "hard": {"safety_assignment": switches,
                 "rations_items": rations,
                 "tour": tour,
                 "sensor_cover": cover, "sensor_cover_status": cover_status},
        "geometry": {"closest_pair": list(pair), "squared_distance": dist2,
                     "product_digits": len(product), "product_head": product[:20],
                     "product_tail": product[-20:]},
    }


def kmp_positions(log, phrase):
    found = radio.kmp_search(log, phrase)
    return {"count": len(found), "first_positions": found[:20]}


def run_case(case):
    started = time.perf_counter()
    try:
        check_case(case)
    except InvalidCase as error:
        return {"case_id": case.case_id, "status": "rejected", "reason": str(error)}
    closed, days = [], []
    days.append(run_day(case, 0, closed))
    for day, wave in enumerate(case.waves.values(), start=1):
        closed = closed + list(wave)
        days.append(run_day(case, day, closed))
    result = {"case_id": case.case_id, "status": "solved", "tier": case.tier,
              "scenario": case.info["scenario"], "days": days, **run_once(case)}
    result["seconds"] = round(time.perf_counter() - started, 3)
    return result


def summary_rows(result):
    """One row per case per day, for results/campaign_summary.csv."""
    if result["status"] != "solved":
        return [{"case_id": result["case_id"], "status": result["status"]}]
    rows = []
    for day in result["days"]:
        row = {"case_id": result["case_id"], "status": "solved", "tier": result["tier"],
               "scenario": result["scenario"], "day": day["day"],
               "closed_roads": len(day["closed_roads"]),
               "cargo_value": day["cargo"]["value"], "crates_loaded": len(day["cargo"]["crates"]),
               "reachable": day["routes"]["reachable_count"],
               "cable_cost": day["cable"]["cost"]}
        for i, (t, plan) in enumerate(day["routes"]["targets"].items()):
            row[f"target_{i}"] = t
            row[f"target_{i}_cost"] = plan["cheapest_cost"] if plan["cheapest_cost"] is not None else "unreachable"
            row[f"target_{i}_fewest_roads_cost"] = plan["fewest_roads_cost"] if plan["fewest_roads_cost"] is not None else "unreachable"
        rows.append(row)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the LIFELINE relief-command engine.")
    parser.add_argument("--workbook", default="cases.xlsx", type=Path)
    parser.add_argument("--out", default="results", type=Path)
    parser.add_argument("--seed", default=42, type=int)
    parser.add_argument("--cases", nargs="*", type=int, help="case numbers to run (default: all)")
    parser.add_argument("--skip-workbook-check", action="store_true",
                        help="skip the full Phase 1 validator run (it takes a few seconds)")
    args = parser.parse_args(argv)
    sys.set_int_max_str_digits(0)

    if not args.skip_workbook_check:
        bad = check_workbook(args.workbook, args.seed)
        if bad:
            for cid, problems in bad.items():
                print(f"{cid} rejected by validator: {'; '.join(problems)}")
            print("Workbook failed validation; stopping.")
            return 1
        print("Workbook passed validation V1 to V8.")

    cases = load_cases(args.workbook)
    if args.cases:
        wanted = {f"{args.seed}-{k:02d}" for k in args.cases}
        cases = {cid: c for cid, c in cases.items() if cid in wanted}

    args.out.mkdir(parents=True, exist_ok=True)
    samples = args.out / "sample_outputs"
    samples.mkdir(exist_ok=True)
    rows = []
    for cid, case in cases.items():
        result = run_case(case)
        rows.extend(summary_rows(result))
        if cid in SAMPLE_CASES:
            (samples / f"{cid}.json").write_text(json.dumps(result, indent=1))
        print(f"{cid} {result['status']}" + (f" in {result['seconds']}s" if "seconds" in result else ""))

    fields = []
    for row in rows:
        fields += [k for k in row if k not in fields]
    with open(args.out / "campaign_summary.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {args.out / 'campaign_summary.csv'} and sample outputs for {', '.join(c for c in SAMPLE_CASES if c in cases)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
