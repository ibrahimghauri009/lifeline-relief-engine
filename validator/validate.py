"""Validate LIFELINE workbook structure, values, planted witnesses and computed claims."""

import argparse
import re
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook

from schema import ALPHABET, HEADERS, PATTERN_LENGTHS, TEXT, limits, module_fingerprints, tier_for
from validator import check_math as math


def read_cases(path, seed, case_numbers):
    expected = {f"{seed}-{number:02d}": number for number in case_numbers}
    groups = {cid: {sheet: [] for sheet in HEADERS} for cid in expected}
    issues = defaultdict(list)

    def flag(rule, message, cid="WORKBOOK"):
        issues[cid].append(f"{rule} {message}")

    workbook = load_workbook(path, read_only=True, data_only=False)
    try:
        if workbook.sheetnames != list(HEADERS):
            flag("V1", "sheet names or order do not match")
        with ZipFile(path) as archive:
            for member in archive.namelist():
                if member.startswith("xl/worksheets/sheet") and member.endswith(".xml"):
                    if re.search(rb"<(?:[\w.-]+:)?mergeCells?\b", archive.read(member)):
                        flag("V1", f"merged cells in {member}")

        for sheet, fields in HEADERS.items():
            if sheet not in workbook:
                continue
            rows = workbook[sheet].iter_rows()
            header = tuple(cell.value for cell in next(rows, ()))
            if header != fields:
                flag("V1", f"{sheet} header must be {', '.join(fields)}")
                continue
            previous = None
            for line, cells in enumerate(rows, 2):
                values = tuple(cell.value for cell in cells)
                cid = values[0] if values and isinstance(values[0], str) else None
                if not values or cid not in groups:
                    flag("V1", f"{sheet}:{line} has a missing or unexpected case_id ({cid!r})")
                    continue
                if len(values) != len(fields) or any(value is None for value in values):
                    flag("V1", f"{sheet}:{line} has empty or extra cells", cid)
                    continue
                text_fields = TEXT.get(sheet, set()) | {"case_id"}
                valid = all(
                    (type(value) is str and value.isascii() and cell.data_type in {"s", "inlineStr"})
                    if field in text_fields else (type(value) is int and cell.data_type == "n")
                    for field, value, cell in zip(fields, values, cells)
                )
                if not valid:
                    flag("V2", f"{sheet}:{line} must contain the prescribed text and integer cell types", cid)
                    continue
                sort_key = values[:2]
                if previous is not None and sort_key < previous:
                    flag("V1", f"{sheet}:{line} is out of order by the first two columns", cid)
                previous = sort_key
                groups[cid][sheet].append(values[1:])
    finally:
        workbook.close()
    return expected, groups, issues


class CaseChecks:
    def __init__(self, cid, number, seed, data, issues):
        self.cid = cid
        self.number = number
        self.seed = seed
        self.data = data
        self.issues = issues
        self.tier = tier_for(number)
        self.story = number % 6 + 1
        self.metrics = {}

    def check(self, condition, rule, message):
        if not condition:
            self.issues[self.cid].append(f"{rule} {message}")
        return condition

    def size(self, key, count):
        low, high = limits(key, self.number)
        return self.check(low <= count <= high, "V2", f"{key} size {count} outside {low}..{high}")

    def ids(self, key, start=0):
        rows = self.data[key]
        self.check([row[0] for row in rows] == list(range(start, start + len(rows))),
                   "V3", f"{key} IDs are not consecutive from {start}")

    def cargo(self, capacity):
        crates = self.data["crates"]
        self.ids("crates", 1)
        size_ok = self.size("crates", len(crates))
        values_ok = self.check(
            all(0 <= cat <= 4 and 1 <= weight <= 20 and 10 <= value <= 100
                and 0 <= expiry <= 999 and 10000000 <= serial <= 99999999
                for _, cat, weight, value, expiry, serial in crates), "V2", "crate value outside permitted range")
        self.check(len({row[5] for row in crates}) == len(crates), "V3", "crate serials repeat")
        weight = sum(row[2] for row in crates)
        capacity_ok = self.check(capacity >= 1 and weight <= 10 * capacity and 10 * capacity <= 7 * weight,
                                 "V2", "capacity outside 10%..70% of total weight")
        if not (size_ok and values_ok and capacity_ok):
            return None
        if self.story in (1, 2, 4, 6) and self.number < 46:
            category, percentage = {1: ({0, 1}, 55), 2: ({2, 3}, 45),
                                    4: ({4}, 10), 6: ({1, 2}, 55)}[self.story]
            self.check(sum(row[1] in category for row in crates) * 100 >= percentage * len(crates),
                       "V7", "crate category share fails the story signature")
        if self.number < 46 and self.story == 6:
            self.check(2 * sum(row[4] <= 300 for row in crates) >= len(crates),
                       "V7", "too few early-expiring outbreak crates")
        if self.number == 46:
            monotone = math.monotone_crate_fields(crates)
            self.metrics["trap"] = f"{monotone}/5 monotone crate fields"
            self.check(monotone >= 3, "V8", "dock order is monotone in fewer than three fields")
        if self.tier == "S" or self.number == 47:
            optimum = math.cargo_optimum(crates, capacity)
            greedy = math.density_greedy(crates, capacity)
            self.metrics["greedy_fails"] = greedy < optimum
            if self.number == 47:
                self.metrics["trap"] = f"greedy {greedy}, exact {optimum}"
                self.check(5 * greedy <= 3 * optimum, "V8", "density greedy exceeds 60% of optimum")
            return optimum
        return None

    def network(self, targets):
        locations = self.data["locations"]
        roads = self.data["roads"]
        waves = self.data["waves"]
        self.ids("locations")
        self.ids("roads")
        size = len(locations)
        size_ok = self.size("locations", size)
        self.check(size - 1 <= len(roads) <= 3 * size, "V2", "road count outside V-1..3V")
        types = {i: label for i, label, _ in locations}
        penalties = {i: penalty for i, _, penalty in locations}
        locations_ok = self.check(all(label in {"D", "S", "H", "J"} and penalty in {0, 1, 2, 4, 6}
                       for _, label, penalty in locations), "V2", "invalid location type or penalty")
        self.check(types.get(0) == "D" and penalties.get(0) == 0
                   and {"S", "H"} <= set(types.values()), "V2", "HQ/shelter/hospital requirements fail")
        targets_ok = self.check(len(set(targets)) == 3 and all(i and types.get(i) in {"S", "H"}
                                                              for i in targets),
                                "V3", "targets must be three distinct non-HQ shelters or hospitals")
        references = self.check(all(u < v and u in types and v in types for _, u, v, _, _ in roads),
                                "V3", "bad road endpoints")
        self.check(len({(u, v) for _, u, v, _, _ in roads}) == len(roads), "V3", "duplicate road")
        costs_ok = self.check(all(1 <= minutes <= 60 and 1 <= cable <= 100
                                  for _, _, _, minutes, cable in roads), "V2", "invalid road minutes or cable")
        road_ids = {row[0] for row in roads}
        blocked = {road for _, road in waves}
        wave_sizes = Counter(wave for wave, _ in waves)
        self.size("wave_count", len(wave_sizes))
        self.check(blocked <= road_ids and all(wave >= 0 for wave in wave_sizes), "V3",
                   "invalid road or wave reference")
        self.check(len(blocked) == len(waves) and all(1 <= amount <= max(1, len(roads) // 4)
                                                     for amount in wave_sizes.values()),
                   "V4", "waves overlap or exceed their size limit")
        if not (size_ok and locations_ok and references and costs_ok and set(types) == set(range(size))):
            return
        ordered_penalties = [penalties[i] for i in range(size)]
        graph = math.adjacency(roads, ordered_penalties)
        hops, fewest_costs = math.hops_and_costs(graph)
        connected = self.check(len(hops) == size, "V4", "roads are disconnected before closures")
        if self.number < 46:
            edges = len(roads)
            story = self.story
            if story == 1:
                self.check(22 * size <= 20 * edges <= 32 * size
                           and 5 * sum(p >= 2 for p in ordered_penalties) >= 2 * size
                           and len(wave_sizes) >= 3, "V7", "delta road/penalty/wave signature fails")
            if story == 2:
                self.check(20 * size <= 20 * edges <= 26 * size, "V7", "mountain degree signature fails")
            if story == 3:
                self.check(4 * sum(label == "S" for label in types.values()) >= size
                           and len(wave_sizes) >= 3, "V7", "coastal shelter/wave signature fails")
            if story == 4:
                self.check(4 * edges >= 7 * size, "V7", "urban degree signature fails")
            if story == 5:
                closed_hops, _ = math.hops_and_costs(math.adjacency(roads, ordered_penalties, blocked))
                self.check(10 * edges <= 12 * size and max(map(len, graph)) <= 4
                           and max(hops.values()) >= size // 4 and len(wave_sizes) >= 3
                           and any(target not in closed_hops for target in targets),
                           "V7", "landslide degree/depth/closure signature fails")
        if (self.tier == "S" or self.number == 48) and connected and targets_ok:
            cheapest = math.cheapest_costs(graph)
            target = max(targets, key=lambda i: Fraction(fewest_costs[i], cheapest[i]))
            self.metrics["route_differs"] = fewest_costs[target] > cheapest[target]
            if self.number == 48:
                long_path = math.distance_witness(graph, hops, 500)
                self.metrics["trap"] = (f"HQ farthest {max(hops.values())} roads, target {target} "
                                        f"fewest-road cost {fewest_costs[target]}, cheapest {cheapest[target]}")
                self.check(long_path and 2 * fewest_costs[target] >= 3 * cheapest[target],
                           "V8", "road-distance or 1.5x route condition fails")

    def radio(self, edit_bound):
        parts = self.data["radio_log"]
        self.ids("radio_log", 1)
        self.ids("radio_patterns")
        log = "".join(part for _, part in parts)
        self.size("log_length", len(log))
        allowed = set(ALPHABET)
        self.check(all(1 <= len(part) <= 10000 for _, part in parts) and set(log) <= allowed,
                   "V5", "log parts are empty, exceed 10,000 symbols, or use invalid symbols")
        patterns = self.data["radio_patterns"]
        self.check(tuple(len(row[1]) for row in patterns) == PATTERN_LENGTHS,
                   "V5", "wrong pattern count or lengths")
        counts = [math.occurrences(log, phrase) for _, phrase, _ in patterns]
        self.check(all(set(phrase) <= allowed and count == actual
                       for (_, phrase, count), actual in zip(patterns, counts))
                   and sum(count > 0 for count in counts) >= 2 and 0 in counts,
                   "V5", "wrong overlapping count, pattern symbols, or presence mix")
        reports = self.data["radio_reports"]
        if self.check(len(reports) == 1, "V2", "expected exactly one report pair"):
            a, b = reports[0]
            a_ok = self.size("report_length", len(a))
            b_ok = self.size("report_length", len(b))
            self.check(set(a + b) <= allowed, "V2", "invalid report symbols")
            if a_ok and b_ok:
                self.check(math.edit_distance(a, b) <= edit_bound <= len(a) + len(b),
                           "V5", "edit_bound fails the independently computed bound")
        if self.story == 3 and self.number < 46:
            self.check(len(set(log)) >= 30, "V7", "coastal log uses fewer than 30 symbols")
        if self.story == 6 and self.number < 46:
            majority = max(Counter(log).values(), default=0)
            self.check(4 * majority >= len(log), "V7", "outbreak log lacks a 25% symbol")
        if self.number == 49 and log:
            near = sum(2 * math.occurrences(log[:-1], phrase[:-1])
                       >= len(log) - len(phrase) + 1 for _, phrase, _ in patterns)
            repeating = math.repeated_block(log)
            self.metrics["trap"] = f"period condition {repeating}, {near}/6 qualifying prefixes"
            self.check(repeating and near >= 4, "V8", "repeat coverage or near-miss prefix rule fails")

    def rescue(self):
        windows = self.data["windows"]
        alarms = self.data["incidents"]
        self.ids("windows", 1)
        self.ids("incidents", 1)
        windows_ok = self.size("windows", len(windows))
        self.size("incidents", len(alarms))
        self.check(all(0 <= start < end <= 1440 and 5 <= end - start <= 480 and 1 <= value <= 100
                       for _, start, end, value in windows), "V2", "invalid window bounds/duration/value")
        if len(windows) >= 8:
            self.check(math.has_touching_pairs(windows), "V2", "fewer than two touching window pairs")
        ticks = [tick for _, tick, _ in alarms]
        priorities = [priority for _, _, priority in alarms]
        self.check(bool(ticks) and ticks[0] == 0 and ticks == sorted(ticks)
                   and all(1 <= priority <= 10 for priority in priorities), "V2", "invalid alarm ticks or priority")
        if self.tier in {"M", "L", "X"} and ticks:
            duration = ticks[-1] + 1
            self.check(12 * duration <= 10 * len(alarms) <= 18 * duration
                       and 1 in priorities and len(set(priorities)) >= 6,
                       "V2", "alarm rate or priority variety fails")
            if self.story == 4 and self.number < 46:
                self.check(2 * len(alarms) >= 3 * duration, "V7", "urban alarm rate below 1.5")
        if self.story == 2 and self.number < 46:
            self.check(sum(priorities) >= 6 * len(alarms), "V7", "mountain mean priority below 6")
        if self.story == 3 and self.number < 46 and windows:
            self.check(math.mean_overlap_at_least_two(windows), "V7", "coastal overlap average below 2")
        return math.window_optima(windows) if self.tier == "S" and windows_ok else (None, None)

    def sites(self, claimed_length):
        sites = self.data["sites"]
        self.ids("sites")
        points = [(x, y) for _, x, y in sites]
        size_ok = self.size("sites", len(points))
        self.check(all(0 <= x <= 999 and 0 <= y <= 999 for x, y in points), "V2", "site coordinates outside range")
        self.check(len(set(points)) == len(points), "V3", "duplicate site coordinates")
        tour = self.data["tour"]
        order = [node for _, node in tour]
        steps = [step for step, _ in tour]
        if self.check(bool(order) and order[0] == 0 and sorted(order) == list(range(len(points)))
                      and steps in [list(range(len(points))), list(range(1, len(points) + 1))],
                      "V6", "planted tour is not a permutation starting at site 0 with consecutive steps"):
            length = math.tour_cost(points, order)
            self.check(length == claimed_length, "V6", "planted tour length is wrong")
            if self.tier in {"L", "X"} and size_ok:
                self.check(length <= math.tour_cost(points, math.nearest_tour(points)),
                           "V6", "planted tour is longer than nearest-neighbor baseline")
        return math.tour_optimum(points) if self.tier == "S" and size_ok else None

    def dimensions_and_drum(self):
        dims = self.data["pipeline_dims"]
        self.ids("pipeline_dims")
        self.size("pipeline_stages", len(dims) - 1)
        self.check(all(2 <= dim <= 100 for _, dim in dims), "V2", "invalid matrix dimension")
        drum = self.data["drum_prices"]
        self.ids("drum_prices", 1)
        size_ok = self.size("drum_prices", len(drum))
        self.check(all(1 <= price <= 500 for _, price in drum)
                   and bool(drum) and any(price != length * drum[0][1] for length, price in drum),
                   "V2", "invalid drum prices or all prices proportional")
        return math.drum_optimum([price for _, price in drum]) if self.tier == "S" and size_ok else None

    def sensors(self, nodes, k):
        size_ok = self.size("sensor_nodes", nodes)
        edges = self.data["sensor_edges"]
        valid = self.check(all(0 <= u < v < nodes for u, v in edges)
                           and len(set(edges)) == len(edges) and len(edges) >= nodes - 1,
                           "V3", "bad, duplicate or insufficient sensor edges")
        cover_rows = self.data["sensor_cover"]
        cover = {node for node, in cover_rows}
        self.check(len(cover_rows) == len(cover) == k and 2 <= k <= nodes // 2
                   and all(0 <= node < nodes for node in cover)
                   and all(u in cover or v in cover for u, v in edges),
                   "V6", "planted sensor cover is invalid")
        return math.cover_optimum(edges) if self.tier == "S" and valid and size_ok else None

    def safety_and_rations(self, switches, target):
        self.size("safety_vars", switches)
        rules = self.data["safety_rules"]
        self.ids("safety_planted", 1)
        # Rule numbers are IDs and must be unique; the statement does not pick a starting index.
        self.check(len({row[0] for row in rules}) == len(rules) and all(row[0] >= 0 for row in rules),
                   "V3", "invalid or duplicate safety rule numbers")
        self.check(2 * switches <= len(rules) <= 6 * switches, "V2", "safety rule ratio outside 2..6")
        assignment = dict(self.data["safety_planted"])
        self.check(len(assignment) == switches and all(1 <= switch <= switches for switch in assignment)
                   and set(assignment.values()) <= {0, 1},
                   "V6", "invalid planted switch assignment")
        literals = [row[1:] for row in rules]
        self.check(all(len({abs(x) for x in clause}) == 3 and all(1 <= abs(x) <= switches for x in clause)
                       for clause in literals), "V3", "rule has bad or repeated switch references")
        self.check(all(any(assignment.get(abs(x)) == int(x > 0) for x in clause)
                       for clause in literals), "V6", "a safety rule is unsatisfied")
        if self.tier in {"M", "L"} and switches > 0:
            self.metrics["safety_density"] = len(rules), switches
            self.check(5 * switches <= 2 * len(rules) <= 12 * switches,
                       "V7", "M/L safety rule ratio outside 2.5..6")
        rations = self.data["rations"]
        self.ids("rations")
        self.size("rations", len(rations))
        self.check(all(1 <= value <= 1000 and planted in (0, 1) for _, value, planted in rations),
                   "V2", "invalid ration value or planted flag")
        self.check(target > 0 and target == sum(value for _, value, chosen in rations if chosen == 1),
                   "V6", "planted ration sum does not equal target")

    def run(self):
        if not self.check(len(self.data["cases"]) == 1, "V1", "expected exactly one cases row"):
            return
        seed, number, tier, scenario, capacity, t0, t1, t2, edit, length, nodes, k, switches, ration = self.data["cases"][0]
        self.check((seed, number, tier, scenario) == (self.seed, self.number, self.tier, self.story),
                   "V1", "case_id, seed, case number, tier and scenario disagree")
        cargo = self.cargo(capacity)
        self.network((t0, t1, t2))
        self.radio(edit)
        count, value = self.rescue()
        tour = self.sites(length)
        drum = self.dimensions_and_drum()
        cover = self.sensors(nodes, k)
        self.safety_and_rations(switches, ration)
        claim = self.data["claims"]
        if self.tier == "S":
            self.check(claim == [(cargo, count, value, drum, tour, cover)],
                       "V5", "small claims do not match independently computed optima")
        else:
            self.check(not claim, "V5", "claims are only allowed for tier S")


def variety(groups, metrics, issues):
    summary = Counter()
    for cid, record in metrics.items():
        if tier_for(int(cid.rsplit("-", 1)[1])) == "S":
            summary["cargo"] += record.get("greedy_fails", False)
            summary["route"] += record.get("route_differs", False)
        if "safety_density" in record:
            rules, switches = record["safety_density"]
            band = "low" if 2 * rules < 7 * switches else "high" if 5 * rules > 24 * switches else "middle"
            summary[band] += 1
    for key, minimum in {"cargo": 5, "route": 5, "low": 5, "middle": 8, "high": 5}.items():
        if summary[key] < minimum:
            issues["WORKBOOK"].append(f"V7 variety {key}: {summary[key]} < {minimum}")

    seen = defaultdict(dict)
    for cid, data in groups.items():
        for name, payload in module_fingerprints(data).items():
            if payload in seen[name]:
                issues[cid].append(f"V7 identical {name} module to {seen[name][payload]}")
            seen[name][payload] = cid
    return summary


def validate(path, seed, case_numbers=None):
    full = case_numbers is None
    expected, groups, issues = read_cases(path, seed, range(50) if full else case_numbers)
    metrics = {}
    for cid, number in expected.items():
        checks = CaseChecks(cid, number, seed, groups[cid], issues)
        checks.run()
        metrics[cid] = checks.metrics
    summary = variety(groups, metrics, issues) if full else {}
    return list(expected), issues, metrics, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", nargs="?", default="cases.xlsx", type=Path)
    parser.add_argument("--seed", default=42, type=int)
    parser.add_argument("--case", type=int, choices=range(50), metavar="0..49",
                        help="Validate an isolated test fixture with only this case")
    args = parser.parse_args()
    try:
        ids, issues, _, _ = validate(args.workbook, args.seed, None if args.case is None else [args.case])
    except (ValueError, OSError, KeyError, BadZipFile) as error:
        print(f"WORKBOOK FAIL V1: {error}")
        return 1
    if issues.get("WORKBOOK"):
        print("WORKBOOK FAIL " + "; ".join(issues["WORKBOOK"]))
    for cid in ids:
        print(f"{cid} FAIL " + "; ".join(issues[cid]) if issues.get(cid) else f"{cid} PASS")
    passed = sum(not issues.get(cid) for cid in ids)
    print(f"{passed}/{len(ids)} cases passed")
    return int(any(issues.values()))


if __name__ == "__main__":
    raise SystemExit(main())
