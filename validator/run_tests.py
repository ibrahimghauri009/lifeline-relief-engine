"""Build isolated workbook fixtures from the submitted data and run the validation suite."""

import argparse
from pathlib import Path

from openpyxl import Workbook

from schema import ALPHABET, HEADERS
from validator.validate import read_cases, validate


def edit(data, sheet, row, column, value):
    fields = list(data[sheet][row])
    fields[HEADERS[sheet].index(column) - 1] = value
    data[sheet][row] = tuple(fields)


def duplicate_wave(data):
    wave = data["waves"][1][0]
    other = next(i for i, row in enumerate(data["waves"]) if row[0] != wave)
    edit(data, "waves", other, "road_no", data["waves"][1][1])


def strip_rare_crates(data):
    data["crates"] = [(i, 0, *rest) for i, _, *rest in data["crates"]]


def shuffle_dock_order(data):
    rows = data["crates"]
    middle = len(rows) // 2
    payload = rows[:middle][::-1] + rows[middle:]
    data["crates"] = [(i, *row[1:]) for i, row in enumerate(payload, 1)]


def erase_expensive_shortcut(data):
    index = next(i for i, row in enumerate(data["roads"]) if row[1:3] == (0, 1))
    edit(data, "roads", index, "minutes", 1)


def erase_near_misses(data):
    for i, (part, old) in enumerate(data["radio_log"]):
        symbols = (ALPHABET * (len(old) // len(ALPHABET) + 1))[:len(old)]
        data["radio_log"][i] = part, symbols


TESTS = {
    0: (
        ("wrong_tier", "V1", lambda d: edit(d, "cases", 0, "tier", "L")),
        ("zero_weight", "V2", lambda d: edit(d, "crates", 0, "weight", 0)),
        ("negative_location_penalty", "V2", lambda d: edit(d, "locations", 1, "penalty", -1000)),
        ("bad_road_endpoint", "V3", lambda d: edit(d, "roads", 0, "v", 9999)),
        ("duplicate_closed_road", "V4", duplicate_wave),
        ("bad_radio_count", "V5", lambda d: edit(d, "radio_patterns", 0, "count", -1)),
    ),
    3: (
        ("huge_safety_vars", "V2", lambda d: edit(d, "cases", 0, "safety_vars", 10**12)),
        ("bad_cargo_claim", "V5", lambda d: edit(d, "claims", 0, "cargo_opt", -1)),
        ("bad_tour_length", "V6", lambda d: edit(d, "cases", 0, "tour_length", 0)),
        ("bad_sensor_cover", "V6", lambda d: edit(d, "sensor_cover", 0, "node", 9999)),
        ("bad_ration_target", "V6", lambda d: edit(d, "cases", 0, "rations_target", -1)),
        ("urban_no_rare_crates", "V7", strip_rare_crates),
    ),
    46: (("unordered_dock", "V8", shuffle_dock_order),),
    47: (("greedy_now_wins", "V8", lambda d: edit(d, "crates", 1, "value", 20)),),
    48: (("cheap_direct_road", "V8", erase_expensive_shortcut),),
    49: (("nonrepeating_radio", "V8", erase_near_misses),),
}


def write_fixture(path, cid, data):
    workbook = Workbook(write_only=True)
    for sheet, header in HEADERS.items():
        worksheet = workbook.create_sheet(sheet)
        worksheet.append(header)
        for row in sorted(data[sheet]):
            worksheet.append((cid, *row))
    workbook.save(path)


def run(workbook, seed, fixtures, report):
    case_ids, issues, metrics, summary = validate(workbook, seed)
    output = [f"LIFELINE PHASE 1 | seed {seed}", "", "FULL DATASET"]
    for cid in case_ids:
        output.append(f"{cid} FAIL | {'; '.join(issues[cid])}" if issues.get(cid) else f"{cid} PASS")
    output.extend(issues.get("WORKBOOK", ()))
    passed = sum(not issues.get(cid) for cid in case_ids)
    output += [f"{passed}/{len(case_ids)} cases passed", "",
               "VARIETY AND TRAP MEASUREMENTS",
               f"Small cargo greedy failures: {summary.get('cargo', 0)} (minimum 5)",
               f"Small route cost/hop differences: {summary.get('route', 0)} (minimum 5)",
               f"M/L safety ratios, low/middle/high: {summary.get('low', 0)}/"
               f"{summary.get('middle', 0)}/{summary.get('high', 0)} (minima 5/8/5)"]
    for number in range(46, 50):
        cid = f"{seed}-{number:02d}"
        output.append(f"{cid}: {metrics[cid].get('trap', 'unavailable')}")
    good = not any(issues.values())
    if not good:
        report.write_text("\n".join(output) + "\n", encoding="utf-8")
        return False

    _, cases, _ = read_cases(workbook, seed, range(50))
    fixtures.mkdir(parents=True, exist_ok=True)
    output += ["", "ISOLATED BASELINES AND MUTATION TESTS"]
    rejected = 0
    total = sum(map(len, TESTS.values()))
    for number, tests in TESTS.items():
        cid = f"{seed}-{number:02d}"
        data = cases[cid]
        baseline = fixtures / f"{cid}_valid.xlsx"
        write_fixture(baseline, cid, data)
        _, baseline_issues, _, _ = validate(baseline, seed, [number])
        baseline_ok = not any(baseline_issues.values())
        output.append(f"{baseline.name}: {'PASS' if baseline_ok else 'UNEXPECTED FAILURE'}")
        good &= baseline_ok
        for label, rule, change in tests:
            modified = {sheet: rows.copy() for sheet, rows in data.items()}
            change(modified)
            target = fixtures / f"{cid}_broken_{label}.xlsx"
            write_fixture(target, cid, modified)
            _, fixture_issues, _, _ = validate(target, seed, [number])
            reasons = fixture_issues.get(cid, []) + fixture_issues.get("WORKBOOK", [])
            expected = any(reason.startswith(rule + " ") for reason in reasons)
            rejected += expected
            good &= expected
            status = "REJECTED AS EXPECTED" if expected else "UNEXPECTED RESULT"
            output.append(f"{target.name}: {status} ({rule}) | {'; '.join(reasons)}")
    output += [f"{rejected}/{total} broken copies rejected with the expected rule"]
    report.write_text("\n".join(output) + "\n", encoding="utf-8")
    print(f"{passed}/50 cases passed. {rejected}/{total} broken copies rejected. See {report}.")
    return good


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, default=Path("cases.xlsx"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--fixtures", type=Path, default=Path("validator/tests"))
    parser.add_argument("--report", type=Path, default=Path("validation_report.txt"))
    args = parser.parse_args()
    return 0 if run(args.workbook, args.seed, args.fixtures, args.report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
