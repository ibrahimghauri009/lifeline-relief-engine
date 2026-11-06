"""Independent calculations used to verify workbook claims and traps."""

from bisect import bisect_right
from collections import Counter, deque
from fractions import Fraction
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations


def cargo_optimum(crates, capacity):
    table = [0] * (capacity + 1)
    for _, _, weight, value, _, _ in crates:
        for budget in range(capacity, weight - 1, -1):
            table[budget] = max(table[budget], table[budget - weight] + value)
    return table[-1]


def density_greedy(crates, capacity):
    value = 0
    ordered = sorted(crates, key=lambda row: (-Fraction(row[3], row[2]), row[0]))
    for _, _, weight, reward, _, _ in ordered:
        if weight <= capacity:
            capacity -= weight
            value += reward
    return value


def window_optima(windows):
    ordered = sorted(windows, key=lambda row: (row[2], row[1]))
    finishes = [row[2] for row in ordered]
    counts = [0]
    values = [0]
    for i, (_, start, _, value) in enumerate(ordered):
        previous = bisect_right(finishes, start, 0, i)
        counts.append(max(counts[i], 1 + counts[previous]))
        values.append(max(values[i], value + values[previous]))
    return counts[-1], values[-1]


def mean_overlap_at_least_two(windows):
    ends = []
    intersections = 0
    for _, start, finish, _ in sorted(windows, key=lambda row: row[1]):
        while ends and ends[0] <= start:
            heappop(ends)
        intersections += len(ends)
        heappush(ends, finish)
    return intersections >= len(windows)


def drum_optimum(prices):
    best = [0]
    for length in range(1, len(prices) + 1):
        best.append(max(prices[piece] + best[length - piece - 1] for piece in range(length)))
    return best[-1]


def tour_cost(points, order):
    closed = order + [order[0]]
    return sum(sum(abs(a - b) for a, b in zip(points[u], points[v]))
               for u, v in zip(closed, closed[1:]))


def nearest_tour(points):
    left = set(range(1, len(points)))
    route = [0]
    while left:
        x, y = points[route[-1]]
        stop = min((abs(points[i][0] - x) + abs(points[i][1] - y), i) for i in left)[1]
        route.append(stop)
        left.remove(stop)
    return route


def tour_optimum(points):
    size = len(points)
    distances = [[abs(a - c) + abs(b - d) for c, d in points] for a, b in points]

    @lru_cache(maxsize=None)
    def visit(mask, last):
        if not mask:
            return distances[last][0]
        return min(distances[last][node] + visit(mask ^ (1 << node), node)
                   for node in range(1, size) if mask & (1 << node))

    return visit((1 << size) - 2, 0)


def cover_optimum(edges):
    @lru_cache(maxsize=None)
    def solve(remaining):
        if not remaining:
            return 0
        u, v = remaining[0]
        return 1 + min(solve(tuple(edge for edge in remaining if node not in edge)) for node in (u, v))

    return solve(tuple(edges))


def edit_distance(a, b):
    previous = list(range(len(b) + 1))
    for i, char in enumerate(a, 1):
        current = [i]
        for j, other in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[-1] + 1,
                               previous[j - 1] + (char != other)))
        previous = current
    return previous[-1]


def occurrences(log, phrase):
    total = 0
    start = log.find(phrase)
    while start != -1:
        total += 1
        start = log.find(phrase, start + 1)
    return total


def repeated_block(log):
    # Check the best matching phase-aligned block for each period, allowing noise.
    for period in range(1, 9):
        coverage = sum(Counter(log[offset::period]).most_common(1)[0][1]
                       for offset in range(period))
        if 10 * coverage >= 9 * len(log):
            return True
    # A valid periodic segment can also be surrounded by noisy symbols.
    for period in range(1, 9):
        run = period
        for i in range(period, len(log)):
            run = run + 1 if log[i] == log[i - period] else period
            if 10 * run >= 9 * len(log):
                return True
    return False


def adjacency(roads, penalties, blocked=()):
    graph = [[] for _ in penalties]
    for road, u, v, minutes, _ in roads:
        if road not in blocked:
            graph[u].append((v, minutes + penalties[v]))
            graph[v].append((u, minutes + penalties[u]))
    return graph


def hops_and_costs(graph, source=0):
    """BFS and the minimum cost among paths in the fewest-hop layers."""
    hops = {source: 0}
    costs = {source: 0}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for v, weight in graph[u]:
            if v not in hops:
                hops[v] = hops[u] + 1
                costs[v] = costs[u] + weight
                queue.append(v)
            elif hops[v] == hops[u] + 1:
                costs[v] = min(costs[v], costs[u] + weight)
    return hops, costs


def cheapest_costs(graph):
    costs = {0: 0}
    heap = [(0, 0)]
    while heap:
        distance, u = heappop(heap)
        if distance != costs[u]:
            continue
        for v, weight in graph[u]:
            candidate = distance + weight
            if v not in costs or candidate < costs[v]:
                costs[v] = candidate
                heappush(heap, (candidate, v))
    return costs


def distance_witness(graph, origin_hops, threshold):
    if max(origin_hops.values()) >= threshold:
        return True
    # A failing candidate must rule out every pair, not just pairs from HQ.
    starts = sorted(origin_hops, key=origin_hops.get, reverse=True)
    for source in starts:
        if source == 0:
            continue
        if origin_hops[source] + origin_hops[starts[0]] < threshold:
            break
        hops, _ = hops_and_costs(graph, source)
        if max(hops.values()) >= threshold:
            return True
    return False


def monotone_crate_fields(crates):
    fields = [[row[i] for row in crates] for i in (3, 2, 4, 5)]
    fields.append([Fraction(row[3], row[2]) for row in crates])
    return sum(values == sorted(values) or values == sorted(values, reverse=True)
               for values in fields)


def has_touching_pairs(windows):
    starts = Counter(row[1] for row in windows)
    return sum(starts[row[2]] for row in windows) >= 2
