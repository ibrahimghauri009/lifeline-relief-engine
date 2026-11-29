"""Module B: route planning on today's map.

The map is undirected, but the cost of stepping u -> v is minutes(u, v) +
penalty(v), so a road can cost different amounts in each direction. Every step
cost is at least 1, so there are no negative edges.

Primary:  Dijkstra with our own binary heap, O((V + E) log V), for the cheapest
          route; BFS, O(V + E), for the reachable set and a fewest-roads route.
Baselines: Bellman-Ford, O(VE), for the cheapest route; repeated frontier scans
          over the whole edge list, O(VE), for fewest roads.
"""

from collections import deque

from src.structures import MinHeap

INF = float("inf")


def build_graph(n, roads, penalties, closed=()):
    """Adjacency list of (neighbour, step cost, road_no) with closed roads left out."""
    closed = set(closed)
    adj = [[] for _ in range(n)]
    for road_no, u, v, minutes, _ in roads:
        if road_no in closed:
            continue
        adj[u].append((v, minutes + penalties[v], road_no))
        adj[v].append((u, minutes + penalties[u], road_no))
    return adj


def dijkstra(adj, source=0):
    """Returns (dist, parent). dist[x] is INF when x cannot be reached."""
    n = len(adj)
    dist = [INF] * n
    parent = [-1] * n
    done = [False] * n
    dist[source] = 0
    heap = MinHeap()
    heap.push(0, source)
    while heap:
        d, x = heap.pop()
        if done[x]:
            continue                       # stale entry, a cheaper one was already used
        done[x] = True
        for y, cost, _ in adj[x]:
            nd = d + cost
            if nd < dist[y]:
                dist[y] = nd
                parent[y] = x
                heap.push(nd, y)
    return dist, parent


def bellman_ford(adj, source=0, shuffle_seed=None):
    """Baseline: relax every edge up to V - 1 times, stop early when nothing changes.

    How many passes it needs depends on the order of the edge list. Our maps
    number locations outward from HQ, so in natural order one pass already
    carries distances a long way. shuffle_seed lets the experiments show the
    slow case with the same edges in a random order."""
    n = len(adj)
    dist = [INF] * n
    parent = [-1] * n
    dist[source] = 0
    edges = [(x, y, cost) for x in range(n) for y, cost, _ in adj[x]]
    if shuffle_seed is not None:
        import random
        random.Random(shuffle_seed).shuffle(edges)
    for _ in range(n - 1):
        changed = False
        for x, y, cost in edges:
            if dist[x] + cost < dist[y]:
                dist[y] = dist[x] + cost
                parent[y] = x
                changed = True
        if not changed:
            break
    return dist, parent


def bfs(adj, source=0):
    """Fewest roads. Returns (hops, parent); hops[x] is -1 when unreachable."""
    n = len(adj)
    hops = [-1] * n
    parent = [-1] * n
    hops[source] = 0
    queue = deque([source])
    while queue:
        x = queue.popleft()
        for y, _, _ in adj[x]:
            if hops[y] < 0:
                hops[y] = hops[x] + 1
                parent[y] = x
                queue.append(y)
    return hops, parent


def frontier_scans(adj, source=0):
    """Baseline for fewest roads: each round scans the whole edge list and adds
    every unvisited endpoint of a frontier node. Up to V rounds of E work."""
    n = len(adj)
    hops = [-1] * n
    parent = [-1] * n
    hops[source] = 0
    edges = [(x, y) for x in range(n) for y, _, _ in adj[x]]
    level = 0
    grew = True
    while grew:
        grew = False
        for x, y in edges:
            if hops[x] == level and hops[y] < 0:
                hops[y] = level + 1
                parent[y] = x
                grew = True
        level += 1
    return hops, parent


def path_to(parent, target, source=0):
    if target != source and parent[target] < 0:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    return path[::-1]


def path_cost(adj, path):
    total = 0
    for x, y in zip(path, path[1:]):
        total += min(cost for z, cost, _ in adj[x] if z == y)
    return total


def plan_routes(adj, targets, source=0):
    """Everything module B must report for one day's map."""
    dist, parent = dijkstra(adj, source)
    hops, hop_parent = bfs(adj, source)
    reachable = [x for x in range(len(adj)) if hops[x] >= 0]
    answer = {"reachable": reachable, "targets": {}}
    for t in targets:
        cheapest = path_to(parent, t, source) if dist[t] < INF else None
        fewest = path_to(hop_parent, t, source) if hops[t] >= 0 else None
        answer["targets"][t] = {
            "cheapest_route": cheapest,
            "cheapest_cost": dist[t] if cheapest else None,
            "fewest_roads_route": fewest,
            "fewest_roads": hops[t] if fewest else None,
            "fewest_roads_cost": path_cost(adj, fewest) if fewest else None,
        }
    return answer
