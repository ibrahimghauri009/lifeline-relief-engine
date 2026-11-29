"""Module A: relief inventory (which crates to load on the truck).

Problem: n crates, each with an integer weight w_i and value v_i, and a truck
capacity W. Pick a set with total weight <= W and the largest total value.
This is 0/1 knapsack.

Primary:  dynamic programming over capacities, O(nW) time.
          We keep one row of best values plus one bit-row per crate saying
          "this crate was taken at this capacity", so we can walk back and
          list the crates. That costs O(nW) bits of memory.
Baseline: greedy by value per kg, O(n log n). Fast, but it can be badly wrong
          (case 42-47 was built so greedy gets 22 against an optimum of 100).
"""


def knapsack_dp(crates, capacity):
    """crates: list of dicts with id, weight, value. Returns (best_value, [crate ids])."""
    best = [0] * (capacity + 1)
    took = []                      # took[i][c] == 1 if crate i is used at capacity c
    for crate in crates:
        w, v = crate["weight"], crate["value"]
        row = bytearray(capacity + 1)
        # go from high capacity to low so each crate is used at most once
        for c in range(capacity, w - 1, -1):
            with_it = best[c - w] + v
            if with_it > best[c]:
                best[c] = with_it
                row[c] = 1
        took.append(row)

    chosen = []
    c = capacity
    for i in range(len(crates) - 1, -1, -1):
        if took[i][c]:
            chosen.append(crates[i]["id"])
            c -= crates[i]["weight"]
    chosen.reverse()
    return best[capacity], chosen


def greedy_by_density(crates, capacity):
    """Baseline: take crates in decreasing value/weight order, skip what does not fit.
    Ties go to the lower crate id. Compares a/b > c/d as a*d > c*b to stay in integers."""
    order = sorted(crates, key=lambda c: (_Density(c["value"], c["weight"]), c["id"]))
    total, room, chosen = 0, capacity, []
    for crate in order:
        if crate["weight"] <= room:
            room -= crate["weight"]
            total += crate["value"]
            chosen.append(crate["id"])
    return total, sorted(chosen)


class _Density:
    """Sort key that orders by value/weight descending using exact integer comparison."""
    __slots__ = ("value", "weight")

    def __init__(self, value, weight):
        self.value, self.weight = value, weight

    def __lt__(self, other):
        return self.value * other.weight > other.value * self.weight

    def __eq__(self, other):
        return self.value * other.weight == other.value * self.weight


def usable_crates(crates, hour):
    """The 'values of the day': a crate that expired before this hour is worth nothing."""
    return [c for c in crates if c["expiry"] >= hour]
