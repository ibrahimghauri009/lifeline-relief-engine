"""Validation layer: nothing reaches a decision module before it passes here.

Two levels of checking:
1. check_workbook reruns the full Phase 1 validator (rules V1 to V8) on the file.
2. check_case does fast structural checks on one loaded Case, so a module never
   sees missing sheets, bad references or impossible values. The coordinator
   calls it for every case, and the fault-injection tests feed it broken data.
"""

from collections import deque

from schema import ALPHABET


class InvalidCase(ValueError):
    """Raised when a case is not safe to solve."""


def check_workbook(path, seed=42, case_numbers=None):
    """Run the Phase 1 validator. Returns {case_id: [problems]} for failing cases only."""
    from validator.validate import validate
    ids, issues, _, _ = validate(path, seed, case_numbers)
    return {cid: list(found) for cid, found in issues.items() if found}


def _need(condition, message, problems):
    if not condition:
        problems.append(message)


def case_problems(case):
    """Return a list of human-readable problems. Empty list means the case is safe."""
    problems = []
    info = case.info
    needed = ("crates", "locations", "roads", "radio_log", "radio_patterns", "radio_reports",
              "windows", "incidents", "sites", "pipeline_dims", "drum_prices", "sensor_edges",
              "safety_rules", "rations")
    for sheet in needed:
        _need(case.sheets.get(sheet), f"sheet {sheet} has no rows for this case", problems)
    if problems:
        return problems

    # A. crates and capacity
    crates = case.crates
    _need(isinstance(info.get("capacity"), int) and info["capacity"] >= 1, "capacity must be a positive integer", problems)
    for c in crates:
        if not (isinstance(c["weight"], int) and 1 <= c["weight"] <= 20 and isinstance(c["value"], int) and c["value"] >= 1):
            problems.append(f"crate {c['id']} has a bad weight or value")
            break
    _need([c["id"] for c in crates] == list(range(1, len(crates) + 1)), "crate ids are not 1..n", problems)

    # B / F. road network
    n = case.location_count
    _need([row[0] for row in case.sheets["locations"]] == list(range(n)), "location ids are not 0..V-1", problems)
    _need(all(p >= 0 for p in case.penalties), "negative location penalty", problems)
    seen = set()
    for road_no, u, v, minutes, cable in case.roads:
        if not (0 <= u < v < n) or (u, v) in seen or minutes < 1 or cable < 1:
            problems.append(f"road {road_no} has bad endpoints, a repeat pair or a bad weight")
            break
        seen.add((u, v))
    road_ids = {row[0] for row in case.roads}
    closed = [r for roads in case.waves.values() for r in roads]
    _need(all(r in road_ids for r in closed), "a wave closes a road that does not exist", problems)
    _need(len(closed) == len(set(closed)), "a road is closed in two waves", problems)
    _need(all(0 < t < n for t in case.targets), "a target is not a valid non-HQ location", problems)
    if not problems:
        _need(_connected(n, case.roads), "road network is not connected before closures", problems)

    # E. radio
    log = case.radio_log
    _need(log and set(log) <= set(ALPHABET), "radio log is empty or has symbols outside the alphabet", problems)
    a, b = case.reports
    _need(set(a + b) <= set(ALPHABET), "a report has symbols outside the alphabet", problems)

    # C. windows, D. incidents
    _need(all(0 <= s < f <= 1440 and v >= 1 for _, s, f, v in case.windows), "a window has bad times or value", problems)
    ticks = [t for _, t, _ in case.incidents]
    _need(ticks == sorted(ticks) and ticks[0] >= 0, "incident ticks are negative or go backwards", problems)
    _need(all(1 <= p <= 10 for _, _, p in case.incidents), "an incident priority is outside 1..10", problems)

    # G, H, I
    _need(len(case.dims) >= 2 and all(d >= 1 for d in case.dims), "pipeline needs at least one matrix with positive sizes", problems)
    _need(all(p >= 1 for p in case.drum_prices), "drum prices must be positive", problems)
    k = info.get("sensor_nodes")
    _need(all(0 <= u < v < k for u, v in case.sensor_edges), "sensor edge outside 0..sensor_nodes-1", problems)
    sv = info.get("safety_vars")
    _need(all(len(r) == 3 and all(lit != 0 and abs(lit) <= sv for lit in r) for r in case.safety_rules),
          "safety rule refers to a switch that does not exist", problems)
    _need(all(v >= 1 for v in case.ration_values) and info.get("rations_target", 0) >= 1, "ration values and target must be positive", problems)
    _need(len(set(case.sites)) == len(case.sites) and len(case.sites) >= 2, "sites repeat or there are fewer than two", problems)
    return problems


def check_case(case):
    """Raise InvalidCase with every problem found, or return the case unchanged."""
    problems = case_problems(case)
    if problems:
        raise InvalidCase(f"{case.case_id}: " + "; ".join(problems))
    return case


def _connected(n, roads):
    adj = [[] for _ in range(n)]
    for _, u, v, _, _ in roads:
        adj[u].append(v)
        adj[v].append(u)
    seen = [False] * n
    seen[0] = True
    queue = deque([0])
    while queue:
        x = queue.popleft()
        for y in adj[x]:
            if not seen[y]:
                seen[y] = True
                queue.append(y)
    return all(seen)
