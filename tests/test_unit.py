"""Unit tests: each algorithm on tiny inputs where we worked the answer out by hand."""

import random

import pytest

from src.structures import DisjointSet, MinHeap
from src.modules import (alarms, cables, chains, geometry, hard, inventory, radio, routes,
                         scheduling)


def crate(i, w, v, expiry=999):
    return {"id": i, "weight": w, "value": v, "expiry": expiry, "cat": 0, "serial": 10000000 + i}


# ---------- structures ----------
def test_heap_pops_in_order():
    heap = MinHeap()
    numbers = random.Random(1).sample(range(1000), 200)
    for x in numbers:
        heap.push(x, x)
    assert [heap.pop()[0] for _ in range(200)] == sorted(numbers)
    with pytest.raises(IndexError):
        heap.pop()


def test_disjoint_set():
    s = DisjointSet(range(5))
    assert s.union(0, 1) and s.union(3, 4) and not s.union(1, 0)
    assert s.find(0) == s.find(1) and s.find(2) != s.find(3)


# ---------- A ----------
def test_knapsack_beats_greedy_on_classic_example():
    items = [crate(1, 10, 60), crate(2, 20, 100), crate(3, 30, 120)]
    assert inventory.knapsack_dp(items, 50) == (220, [2, 3])
    assert inventory.greedy_by_density(items, 50)[0] == 160


def test_knapsack_edge_cases():
    assert inventory.knapsack_dp([crate(1, 5, 10)], 4) == (0, [])
    assert inventory.knapsack_dp([], 10) == (0, [])


def test_spoiled_crates_dropped():
    items = [crate(1, 1, 10, expiry=5), crate(2, 1, 10, expiry=50)]
    assert [c["id"] for c in inventory.usable_crates(items, 24)] == [2]


# ---------- B ----------
def tiny_map():
    # 0 -- 1 -- 2 and a direct but slow road 0 -- 2; location 2 has penalty 1
    roads = [(0, 0, 1, 2, 5), (1, 1, 2, 2, 5), (2, 0, 2, 10, 1)]
    return routes.build_graph(3, roads, [0, 0, 1]), roads


def test_cheapest_vs_fewest_roads():
    adj, _ = tiny_map()
    plan = routes.plan_routes(adj, [2])["targets"][2]
    assert plan["cheapest_route"] == [0, 1, 2] and plan["cheapest_cost"] == 5
    assert plan["fewest_roads_route"] == [0, 2] and plan["fewest_roads_cost"] == 11


def test_closed_road_makes_target_unreachable():
    _, roads = tiny_map()
    adj = routes.build_graph(3, roads, [0, 0, 1], closed=[1, 2])
    plan = routes.plan_routes(adj, [2])
    assert plan["reachable"] == [0, 1] and plan["targets"][2]["cheapest_route"] is None


def test_baselines_agree_on_random_graphs():
    rng = random.Random(7)
    for _ in range(30):
        n = rng.randint(2, 25)
        roads = [(i - 1, rng.randrange(i), i, rng.randint(1, 60), 1) for i in range(1, n)]
        adj = routes.build_graph(n, roads, [rng.choice([0, 1, 2, 4, 6]) for _ in range(n)])
        assert routes.dijkstra(adj)[0] == routes.bellman_ford(adj)[0]
        assert routes.bfs(adj)[0] == routes.frontier_scans(adj)[0]


# ---------- C ----------
def test_windows_touching_is_allowed():
    w = [(1, 0, 10, 5), (2, 10, 20, 5), (3, 5, 15, 100)]
    assert scheduling.earliest_finish(w)[0] == 2
    assert scheduling.max_value_dp(w) == (100, [3])
    assert scheduling.brute_force(w) == (2, 100)


def test_brute_force_refuses_big_input():
    with pytest.raises(ValueError):
        scheduling.brute_force([(i, i, i + 1, 1) for i in range(30)])


# ---------- D ----------
def test_alarm_order_priority_then_arrival():
    incidents = [(1, 0, 3), (2, 0, 9), (3, 1, 9), (4, 1, 1)]
    expected = [(0, 2), (1, 3), (2, 1), (3, 4)]
    assert alarms.release_with_buckets(incidents) == expected
    assert alarms.release_with_heap(incidents) == expected


def test_alarm_gap_in_ticks():
    incidents = [(1, 0, 5), (2, 5, 5)]
    assert alarms.release_with_buckets(incidents) == [(0, 1), (5, 2)]


# ---------- E ----------
def test_search_finds_overlaps():
    assert radio.kmp_search("AAAA", "AA") == [0, 1, 2]
    assert radio.naive_search("AAAA", "AA") == [0, 1, 2]
    assert radio.kmp_search("ABC", "X") == []


def test_kmp_matches_naive_on_random_text():
    rng = random.Random(3)
    for _ in range(100):
        text = "".join(rng.choice("AB") for _ in range(rng.randint(1, 60)))
        phrase = "".join(rng.choice("AB") for _ in range(rng.randint(1, 5)))
        assert radio.kmp_search(text, phrase) == radio.naive_search(text, phrase)


def test_edit_distance_and_script():
    d, script = radio.edit_distance("KITTEN", "SITTING")
    assert d == 3 and radio.apply_script("KITTEN", script) == "SITTING"
    assert sum(step[0] != "keep" for step in script) == 3
    assert radio.edit_distance_dijkstra("KITTEN", "SITTING") == 3
    assert radio.edit_distance("", "AB")[0] == 2


def test_huffman_is_prefix_free_and_beats_fixed_width():
    log = "A" * 50 + "B" * 20 + "C" * 5 + "D"
    code, bits = radio.huffman_code(log)
    assert radio.is_prefix_free(code) and code["A"] == "1" or len(code["A"]) == 1
    assert bits == 50 * 1 + 20 * 2 + 5 * 3 + 1 * 3
    assert bits < radio.fixed_width_bits(log, 4)[1]
    assert radio.huffman_code("AAA") == ({"A": "0"}, 3)


# ---------- F ----------
def test_kruskal_and_prim_agree():
    roads = [(0, 0, 1, 1, 4), (1, 1, 2, 1, 1), (2, 0, 2, 1, 2), (3, 2, 3, 1, 7)]
    nodes, open_roads = cables.hq_component(4, roads)
    assert cables.kruskal(nodes, open_roads) == (10, [1, 2, 3])
    assert cables.prim_dense(nodes, open_roads)[0] == 10


def test_cable_skips_cut_off_locations():
    roads = [(0, 0, 1, 1, 4), (1, 1, 2, 1, 1)]
    nodes, open_roads = cables.hq_component(3, roads, closed=[1])
    assert nodes == {0, 1} and cables.kruskal(nodes, open_roads) == (4, [0])


# ---------- G ----------
def test_matrix_chain_textbook():
    cost, brackets = chains.matrix_chain([10, 30, 5, 60])
    assert cost == 4500 and brackets == "((M1M2)M3)"
    assert chains.matrix_chain([30, 35, 15, 5, 10, 20, 25])[0] == 15125
    assert chains.chain_greedy([30, 35, 15, 5, 10, 20, 25])[0] >= 15125


def test_rod_cutting_textbook():
    prices = [1, 5, 8, 9, 10, 17, 17, 20]
    assert chains.rod_cutting(prices) == (22, [6, 2])
    total, pieces = chains.rod_greedy(prices)
    assert sum(pieces) == 8 and total <= 22


# ---------- H ----------
def test_dpll_sat_and_unsat():
    rules = [(1, 2, 3), (-1, 2, 3), (1, -2, 3), (1, 2, -3)]
    assignment = hard.dpll(rules, 3)
    assert hard.satisfies(rules, assignment)
    every = [tuple(((1 if m >> i & 1 else -1) * (i + 1)) for i in range(3)) for m in range(8)]
    assert hard.dpll(every, 3) is None and hard.sat_brute(every, 3) is None


def test_subset_sum():
    values = [3, 34, 4, 12, 5, 2]
    picked = hard.subset_sum(values, 9)
    assert sum(values[i] for i in picked) == 9
    assert hard.subset_sum(values, 30) is None and hard.subset_sum_mitm(values, 30) is None
    assert sum(values[i] for i in hard.subset_sum_mitm(values, 9)) == 9


def test_tour_square():
    square = [(0, 0), (10, 10), (0, 10), (10, 0)]
    length, order = hard.held_karp(square)
    assert length == 40 and order[0] == 0
    assert hard.nearest_neighbour(square)[0] >= 40
    assert hard.mst_lower_bound(square) <= 40


def test_two_opt_never_worse_than_start():
    rng = random.Random(5)
    pts = list({(rng.randrange(1000), rng.randrange(1000)) for _ in range(60)})
    start_len, start = hard.nearest_neighbour(pts)
    assert hard.two_opt(pts, start)[0] <= start_len


def test_vertex_cover_star_and_triangle():
    star = [(0, 1), (0, 2), (0, 3)]
    assert hard.vertex_cover_at_most(star, 1) == [0]
    triangle = [(0, 1), (1, 2), (0, 2)]
    assert hard.vertex_cover_at_most(triangle, 1) is None
    assert len(hard.vertex_cover_at_most(triangle, 2)) == 2
    assert len(hard.cover_brute(triangle, 3)) == 2


# ---------- I ----------
def test_closest_pair_small():
    pts = [(0, 0), (5, 5), (6, 5), (100, 100)]
    assert geometry.closest_pair(pts) == (1, (1, 2))
    assert geometry.closest_pair_brute(pts)[0] == 1


def test_big_multiplication_matches_python():
    rng = random.Random(11)
    for _ in range(50):
        x = str(rng.randrange(1, 10 ** rng.randint(1, 600)))
        y = str(rng.randrange(1, 10 ** rng.randint(1, 600)))
        assert geometry.multiply_text(x, y) == str(int(x) * int(y))
        assert geometry.multiply_text(x, y, geometry.schoolbook) == str(int(x) * int(y))


def test_serial_numbers_split():
    crates = [crate(i, 1, 10) for i in range(1, 5)]
    x, y = geometry.serial_numbers(crates)
    assert x == "1000000110000002" and y == "1000000310000004"


def test_bellman_ford_order_does_not_change_the_answer():
    rng = random.Random(9)
    n = 40
    roads = [(i - 1, rng.randrange(i), i, rng.randint(1, 60), 1) for i in range(1, n)]
    adj = routes.build_graph(n, roads, [0] * n)
    assert routes.bellman_ford(adj, shuffle_seed=1)[0] == routes.dijkstra(adj)[0]
