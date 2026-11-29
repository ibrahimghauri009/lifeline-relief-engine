"""Reference tests: our answers against values we did not compute here.

* Tier S: the six exhaustive-search optima stored in the claims sheet.
* Every case: pattern counts and the edit bound from the workbook.
* Trap cases: the behaviour each trap was built to cause.
"""

import pytest

from src.modules import chains, hard, inventory, radio, routes, scheduling

SMALL = [f"42-{k:02d}" for k in range(20)]
ALL = [f"42-{k:02d}" for k in range(50)]


@pytest.mark.parametrize("cid", SMALL)
def test_small_claims(cases, cid):
    case = cases[cid]
    claims = case.claims
    assert inventory.knapsack_dp(case.crates, case.info["capacity"])[0] == claims["cargo_opt"]
    assert scheduling.earliest_finish(case.windows)[0] == claims["window_count_opt"]
    assert scheduling.max_value_dp(case.windows)[0] == claims["window_value_opt"]
    assert chains.rod_cutting(case.drum_prices)[0] == claims["drum_opt"]
    assert hard.held_karp(case.sites)[0] == claims["tour_opt"]
    assert len(hard.minimum_cover(case.sensor_edges)) == claims["cover_min"]


@pytest.mark.parametrize("cid", SMALL)
def test_small_baselines_agree_with_exact(cases, cid):
    case = cases[cid]
    assert scheduling.brute_force(case.windows) == (case.claims["window_count_opt"], case.claims["window_value_opt"])
    edges = case.sensor_edges
    assert len(hard.cover_brute(edges, case.info["sensor_nodes"])) == case.claims["cover_min"]
    assert hard.sat_brute(case.safety_rules, case.info["safety_vars"]) is not None


@pytest.mark.parametrize("cid", ALL)
def test_radio_counts_and_edit_bound(cases, cid):
    case = cases[cid]
    log = case.radio_log
    for _, pattern, count in case.radio_patterns:
        assert len(radio.kmp_search(log, pattern)) == count
    distance, script = radio.edit_distance(*case.reports)
    assert distance <= case.info["edit_bound"]
    assert radio.apply_script(case.reports[0], script) == case.reports[1]


@pytest.mark.parametrize("cid", ALL)
def test_planted_answers_are_matched(cases, cid):
    case = cases[cid]
    picked = hard.subset_sum(case.ration_values, case.info["rations_target"])
    assert sum(case.ration_values[i] for i in picked) == case.info["rations_target"]
    assert hard.satisfies(case.safety_rules, hard.dpll(case.safety_rules, case.info["safety_vars"]))
    cover = hard.vertex_cover_at_most(case.sensor_edges, case.info["sensor_k"])
    assert cover is not None and hard.is_cover(case.sensor_edges, cover)


def test_trap_47_greedy_loses(cases):
    case = cases["42-47"]
    assert inventory.knapsack_dp(case.crates, case.info["capacity"])[0] == 100
    assert inventory.greedy_by_density(case.crates, case.info["capacity"])[0] == 22


def test_trap_48_fewest_roads_is_expensive(cases):
    case = cases["42-48"]
    adj = routes.build_graph(case.location_count, case.roads, case.penalties)
    plans = routes.plan_routes(adj, case.targets)["targets"].values()
    assert any(p["fewest_roads_cost"] >= 1.5 * p["cheapest_cost"] for p in plans)


def test_trap_49_naive_agrees_but_works_harder(cases):
    case = cases["42-49"]
    for _, pattern, count in case.radio_patterns:
        assert radio.naive_search(case.radio_log, pattern) == radio.kmp_search(case.radio_log, pattern)


@pytest.mark.parametrize("cid", ["42-40", "42-46", "42-47", "42-48", "42-49"])
def test_large_tour_not_worse_than_planted(cases, cid):
    case = cases[cid]
    tour = hard.plan_tour(case.sites, time_budget=0.5)
    assert sorted(tour["order"]) == list(range(len(case.sites))) and tour["order"][0] == 0
    assert tour["lower_bound"] <= tour["length"] <= case.info["tour_length"]
