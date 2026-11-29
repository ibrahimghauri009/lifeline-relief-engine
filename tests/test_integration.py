"""Integration tests: the whole engine from workbook to written results."""

import copy
import csv
import json

import pytest

from src import coordinator
from src.modules import alarms, cables, inventory


@pytest.fixture(scope="module")
def flood(cases):
    return coordinator.run_case(cases["42-00"])


@pytest.fixture(scope="module")
def landslide(cases):
    return coordinator.run_case(cases["42-04"])


def test_one_day_per_wave_plus_the_first_morning(cases, flood):
    assert flood["status"] == "solved"
    assert len(flood["days"]) == len(cases["42-00"].waves) + 1
    assert flood["days"][0]["closed_roads"] == []


def test_things_only_get_worse_as_roads_close(landslide):
    days = landslide["days"]
    for before, after in zip(days, days[1:]):
        assert after["routes"]["reachable_count"] <= before["routes"]["reachable_count"]
        assert after["cargo"]["value"] <= before["cargo"]["value"]
        assert set(before["closed_roads"]) <= set(after["closed_roads"])


def test_landslide_cuts_off_a_target(landslide):
    last = landslide["days"][-1]["routes"]["targets"]
    assert any(plan["cheapest_route"] is None for plan in last.values())


def test_cable_covers_exactly_the_reachable_part(landslide):
    for day in landslide["days"]:
        assert day["cable"]["locations"] == day["routes"]["reachable_count"]
        assert len(day["cable"]["roads"]) == day["cable"]["locations"] - 1


def test_day_answers_match_modules_run_directly(cases, flood):
    case = cases["42-00"]
    first = flood["days"][0]
    assert first["cargo"]["value"] == inventory.knapsack_dp(case.crates, case.info["capacity"])[0]
    nodes, roads = cables.hq_component(case.location_count, case.roads)
    assert first["cable"]["cost"] == cables.prim_dense(nodes, roads)[0]


def test_once_per_case_answers(cases, flood):
    case = cases["42-00"]
    assert flood["windows"]["most_windows"] == case.claims["window_count_opt"]
    assert flood["hard"]["tour"]["length"] == case.claims["tour_opt"]
    assert flood["hard"]["sensor_cover_status"] == "found"
    for _, pattern, count in case.radio_patterns:
        assert flood["radio"]["phrases"][pattern]["count"] == count
    assert flood["radio"]["huffman_bits"] <= flood["radio"]["fixed_width_bits"]


def test_bucket_queue_and_heap_agree_on_every_case(cases):
    for case in cases.values():
        assert alarms.release_with_buckets(case.incidents) == alarms.release_with_heap(case.incidents)


def test_command_line_run_writes_results(tmp_path):
    code = coordinator.main(["--cases", "0", "4", "--out", str(tmp_path), "--skip-workbook-check"])
    assert code == 0
    rows = list(csv.DictReader(open(tmp_path / "campaign_summary.csv")))
    assert {r["case_id"] for r in rows} == {"42-00", "42-04"}
    saved = json.loads((tmp_path / "sample_outputs" / "42-00.json").read_text())
    assert saved["status"] == "solved"


def test_a_broken_case_is_reported_not_solved(cases):
    broken = copy.deepcopy(cases["42-01"])
    broken.sheets["waves"] = []                               # keep the waves valid
    broken.sheets["roads"] = broken.sheets["roads"][:1]       # network no longer connected
    result = coordinator.run_case(broken)
    assert result["status"] == "rejected" and "not connected" in result["reason"]
