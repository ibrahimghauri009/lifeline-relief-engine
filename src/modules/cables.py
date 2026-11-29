"""Module F: network planning (laying cable).

Lay cable along roads so every location still reachable from HQ is linked,
with the smallest total cable cost. That is a minimum spanning tree of the HQ
component of today's map.

Primary:  Kruskal with our own union-find, O(E log E). Road maps are sparse
          (E is at most about 3V), so sorting the edges is cheap.
Baseline: Prim's dense version, O(V^2), with no heap. It wins only when the
          graph is close to complete.
Both first run BFS from HQ, so cut-off locations are left out.
"""

from collections import deque

from src.structures import DisjointSet


def hq_component(n, roads, closed=()):
    closed = set(closed)
    adj = [[] for _ in range(n)]
    for road_no, u, v, _, _ in roads:
        if road_no not in closed:
            adj[u].append(v)
            adj[v].append(u)
    seen = {0}
    queue = deque([0])
    while queue:
        x = queue.popleft()
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                queue.append(y)
    open_roads = [r for r in roads if r[0] not in closed and r[1] in seen]
    return seen, open_roads


def kruskal(nodes, roads):
    """roads: (road_no, u, v, minutes, cable). Returns (total cable, [road_no])."""
    sets = DisjointSet(nodes)
    total, used = 0, []
    for road_no, u, v, _, cable in _sort_by_cable(roads):
        if sets.union(u, v):
            total += cable
            used.append(road_no)
            if len(used) == len(nodes) - 1:
                break
    return total, sorted(used)


def _sort_by_cable(roads):
    """Merge sort on (cable, road_no); written out so the core of Kruskal is ours."""
    items = list(roads)
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left, right = _sort_by_cable(items[:mid]), _sort_by_cable(items[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if (left[i][4], left[i][0]) <= (right[j][4], right[j][0]):
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:]); out.extend(right[j:])
    return out


def prim_dense(nodes, roads):
    """Baseline: grow the tree from HQ, each step scanning every outside node."""
    nodes = sorted(nodes)
    index = {x: i for i, x in enumerate(nodes)}
    n = len(nodes)
    INF = float("inf")
    # cheapest road between each pair (there are no repeated pairs, but stay safe)
    best_road = [dict() for _ in range(n)]
    for road_no, u, v, _, cable in roads:
        a, b = index[u], index[v]
        if b not in best_road[a] or cable < best_road[a][b][0]:
            best_road[a][b] = (cable, road_no)
            best_road[b][a] = (cable, road_no)
    in_tree = [False] * n
    link = [(INF, -1)] * n
    link[index[0]] = (0, -1)
    total, used = 0, []
    for _ in range(n):
        pick, pick_cost = -1, INF
        for i in range(n):
            if not in_tree[i] and link[i][0] < pick_cost:
                pick, pick_cost = i, link[i][0]
        if pick < 0:
            break
        in_tree[pick] = True
        if link[pick][1] >= 0:
            total += pick_cost
            used.append(link[pick][1])
        for j, (cable, road_no) in best_road[pick].items():
            if not in_tree[j] and cable < link[j][0]:
                link[j] = (cable, road_no)
    return total, sorted(used)
