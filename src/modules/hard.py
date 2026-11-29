"""Module H: four hard planning questions (all NP-hard in general).

We use exact methods whenever the size allows and say clearly when an answer
is only "feasible, not proven optimal".

1. Safety rules (3-SAT): rules are clauses of three literals over v switches.
   Primary:  DPLL (unit propagation + branching on the most frequent switch),
             O(m 2^v) in the worst case but it prunes hard in practice.
   Baseline: try all 2^v assignments (only run for small v).
2. Rations (subset sum): pick items adding up exactly to R.
   Primary:  DP over reachable sums, O(nR) time, O(R) space.
   Baseline: meet in the middle, O(n 2^(n/2)) (only run for n <= 40).
3. Shortest closed tour (TSP, Manhattan distance), starting at site 0.
   Primary:  Held-Karp DP, O(n^2 2^n), exact, used up to 16 sites.
             Above that: nearest neighbour then 2-opt improvement, reported
             with a lower bound (MST weight) and never called optimal.
   Baseline: nearest neighbour, O(n^2).
4. Sensor cover (vertex cover): at most k nodes touching every edge.
   Primary:  bounded search tree. Reduction rules (degree 1, degree > k),
             then branch on a highest-degree node: take it, or take all its
             neighbours. O(2^k (V + E)) worst case.
   Baseline: try all subsets by size (only run for small graphs).
"""

import time
from itertools import combinations


# ---------- 1. safety rules ----------
def dpll(rules, switches):
    """rules: list of 3-tuples of non-zero ints. Returns {switch: 0/1} or None."""
    clauses = [tuple(r) for r in rules]
    result = _dpll(clauses, {})
    if result is None:
        return None
    return {s: int(result.get(s, False)) for s in range(1, switches + 1)}


def _dpll(clauses, assignment):
    clauses, assignment = list(clauses), dict(assignment)
    while True:                                    # unit propagation
        simplified = []
        unit = None
        for clause in clauses:
            if any(assignment.get(abs(l)) == (l > 0) for l in clause):
                continue                           # clause already true
            free = [l for l in clause if abs(l) not in assignment]
            if not free:
                return None                        # clause false: dead end
            if len(free) == 1 and unit is None:
                unit = free[0]
            simplified.append(free)
        clauses = simplified
        if not clauses:
            return assignment
        if unit is None:
            break
        assignment[abs(unit)] = unit > 0
    counts = {}
    for clause in clauses:
        for l in clause:
            counts[l] = counts.get(l, 0) + 1
    literal = max(counts, key=lambda l: (counts[l] + counts.get(-l, 0), counts[l], -abs(l)))
    for value in (literal > 0, literal <= 0):
        found = _dpll(clauses, {**assignment, abs(literal): value})
        if found is not None:
            return found
    return None


def sat_brute(rules, switches, limit=22):
    if switches > limit:
        raise ValueError(f"enumeration refuses {switches} switches (limit {limit})")
    for mask in range(1 << switches):
        if all(any(((mask >> (abs(l) - 1)) & 1) == (l > 0) for l in r) for r in rules):
            return {s: (mask >> (s - 1)) & 1 for s in range(1, switches + 1)}
    return None


def satisfies(rules, assignment):
    return all(any(assignment[abs(l)] == (1 if l > 0 else 0) for l in r) for r in rules)


# ---------- 2. rations ----------
def subset_sum(values, target):
    """Returns sorted list of item indexes adding up to target, or None."""
    came = [-1] * (target + 1)          # came[s]: item that first made sum s reachable
    reach = bytearray(target + 1)
    reach[0] = 1
    for i, v in enumerate(values):
        for s in range(target, v - 1, -1):
            if not reach[s] and reach[s - v]:
                reach[s] = 1
                came[s] = i
        if reach[target]:
            break
    if not reach[target]:
        return None
    items, s = [], target
    while s:
        i = came[s]
        items.append(i)
        s -= values[i]
    return sorted(items)


def subset_sum_mitm(values, target, limit=40):
    n = len(values)
    if n > limit:
        raise ValueError(f"meet in the middle refuses {n} items (limit {limit})")
    half = n // 2
    left, right = values[:half], values[half:]

    def all_sums(part, offset):
        sums = {0: ()}
        for i, v in enumerate(part):
            for s, picked in list(sums.items()):
                if s + v <= target and s + v not in sums:
                    sums[s + v] = picked + (offset + i,)
        return sums

    left_sums = all_sums(left, 0)
    right_sums = all_sums(right, half)
    for s, picked in left_sums.items():
        rest = right_sums.get(target - s)
        if rest is not None:
            return sorted(picked + rest)
    return None


# ---------- 3. tour ----------
def manhattan(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def tour_length(points, order):
    return sum(manhattan(points[a], points[b]) for a, b in zip(order, order[1:] + order[:1]))


def held_karp(points, limit=16):
    """Exact shortest closed tour from site 0. Returns (length, order)."""
    n = len(points)
    if n > limit:
        raise ValueError(f"Held-Karp refuses {n} sites (limit {limit})")
    if n == 1:
        return 0, [0]
    m = n - 1                                     # sites 1..n-1 are bits 0..m-1
    dist = [[manhattan(points[i], points[j]) for j in range(n)] for i in range(n)]
    INF = float("inf")
    size = 1 << m
    best = [[INF] * m for _ in range(size)]
    back = [[-1] * m for _ in range(size)]
    for j in range(m):
        best[1 << j][j] = dist[0][j + 1]
    for mask in range(1, size):
        row = best[mask]
        for j in range(m):
            here = row[j]
            if here == INF or not (mask >> j) & 1:
                continue
            for k in range(m):
                if (mask >> k) & 1:
                    continue
                nxt = mask | (1 << k)
                c = here + dist[j + 1][k + 1]
                if c < best[nxt][k]:
                    best[nxt][k] = c
                    back[nxt][k] = j
    full = size - 1
    end = min(range(m), key=lambda j: best[full][j] + dist[j + 1][0])
    length = best[full][end] + dist[end + 1][0]
    order, mask, j = [], full, end
    while j >= 0:
        order.append(j + 1)
        mask, j = mask ^ (1 << j), back[mask][j]
    return length, [0] + order[::-1]


def nearest_neighbour(points):
    n = len(points)
    order, seen = [0], [False] * n
    seen[0] = True
    for _ in range(n - 1):
        here = points[order[-1]]
        nxt = min((i for i in range(n) if not seen[i]), key=lambda i: (manhattan(here, points[i]), i))
        seen[nxt] = True
        order.append(nxt)
    return tour_length(points, order), order


def two_opt(points, order, time_budget=2.0):
    """Reverse tour segments while that shortens the tour. Site 0 stays first."""
    order = list(order)
    n = len(order)
    deadline = time.perf_counter() + time_budget
    improved = True
    while improved and time.perf_counter() < deadline:
        improved = False
        for i in range(1, n - 1):
            a, b = points[order[i - 1]], points[order[i]]
            for j in range(i + 1, n):
                c, d = points[order[j]], points[order[(j + 1) % n]]
                if manhattan(a, c) + manhattan(b, d) < manhattan(a, b) + manhattan(c, d):
                    order[i:j + 1] = order[i:j + 1][::-1]
                    improved = True
                    b = points[order[i]]
    return tour_length(points, order), order


def mst_lower_bound(points):
    """Any closed tour is at least as long as a minimum spanning tree (Prim, O(n^2))."""
    n = len(points)
    INF = float("inf")
    link = [INF] * n
    link[0] = 0
    used = [False] * n
    total = 0
    for _ in range(n):
        u = min((i for i in range(n) if not used[i]), key=lambda i: link[i])
        used[u] = True
        total += link[u]
        for v in range(n):
            if not used[v]:
                d = manhattan(points[u], points[v])
                if d < link[v]:
                    link[v] = d
    return total


def plan_tour(points, exact_limit=16, time_budget=2.0):
    if len(points) <= exact_limit:
        length, order = held_karp(points, exact_limit)
        return {"length": length, "order": order, "status": "optimal (Held-Karp)", "lower_bound": length}
    nn_length, nn_order = nearest_neighbour(points)
    length, order = two_opt(points, nn_order, time_budget)
    return {"length": length, "order": order, "status": "feasible, not proven optimal (2-opt)",
            "lower_bound": mst_lower_bound(points), "nearest_neighbour_length": nn_length}


# ---------- 4. sensor cover ----------
class SearchBudgetExceeded(RuntimeError):
    pass


def vertex_cover_at_most(edges, k, node_budget=2_000_000):
    """Returns a sorted cover with at most k nodes, or None if none exists.
    Raises SearchBudgetExceeded if the search tree grows past node_budget."""
    adj = {}
    for u, v in edges:
        adj.setdefault(u, set()).add(v)
        adj.setdefault(v, set()).add(u)
    counter = [0]
    found = _cover(adj, k, counter, node_budget)
    return None if found is None else sorted(found)


def _remove(adj, nodes):
    adj = {x: set(ns) for x, ns in adj.items()}
    for x in nodes:
        for y in adj.pop(x, ()):
            if y in adj:
                adj[y].discard(x)
    return {x: ns for x, ns in adj.items() if ns}


def _cover(adj, k, counter, budget):
    counter[0] += 1
    if counter[0] > budget:
        raise SearchBudgetExceeded("cover search tree too large")
    taken = []
    while True:                                   # reduction rules
        if k < 0:
            return None                            # the rules already used more than k nodes
        if not adj:
            return taken
        forced = None
        for x, ns in adj.items():
            if len(ns) > k:
                forced = [x]                       # x must be in any cover of size <= k
                break
            if len(ns) == 1:
                forced = [next(iter(ns))]          # take the neighbour of a leaf
                break
        if forced is None:
            break
        taken += forced
        k -= len(forced)
        adj = _remove(adj, forced)
    edge_count = sum(len(ns) for ns in adj.values()) // 2
    max_degree = max(len(ns) for ns in adj.values())
    if k <= 0 or edge_count > k * max_degree:
        return None                                # k nodes cannot touch this many edges
    v = max(adj, key=lambda x: (len(adj[x]), -x))
    for pick in ([v], sorted(adj[v])):
        if len(pick) <= k:
            sub = _cover(_remove(adj, pick), k - len(pick), counter, budget)
            if sub is not None:
                return taken + pick + sub
    return None


def minimum_cover(edges, upper=None):
    """Smallest cover by asking 'at most k?' for k = 0, 1, 2, ..."""
    nodes = {x for e in edges for x in e}
    upper = len(nodes) if upper is None else upper
    for k in range(upper + 1):
        found = vertex_cover_at_most(edges, k)
        if found is not None:
            return found
    return None


def cover_brute(edges, nodes, limit=22):
    """Baseline: smallest cover by checking subsets in size order."""
    if nodes > limit:
        raise ValueError(f"subset search refuses {nodes} nodes (limit {limit})")
    for size in range(nodes + 1):
        for subset in combinations(range(nodes), size):
            chosen = set(subset)
            if all(u in chosen or v in chosen for u, v in edges):
                return sorted(subset)
    return None


def is_cover(edges, nodes):
    chosen = set(nodes)
    return all(u in chosen or v in chosen for u, v in edges)
