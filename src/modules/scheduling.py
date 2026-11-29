"""Module C: rescue scheduling (which windows to staff).

Windows are intervals [start, finish). Two windows are compatible when they do
not overlap; touching (one finishes when the other starts) is allowed.

Most windows:
  Primary:  earliest finish first, O(n log n). Always take the window that
            frees the team soonest. This is provably optimal for counting.
  Baseline: try every subset, O(n 2^n). Only possible on tier S.
Most total value:
  Primary:  weighted interval DP with binary search for the last compatible
            window, O(n log n).
  Baseline: earliest finish first again. Fast, but it ignores value, so it
            can miss a lot of it.
"""


def _by_finish(windows):
    return sorted(windows, key=lambda w: (w[2], w[1], w[0]))


def earliest_finish(windows):
    """windows: (id, start, finish, value). Returns (count, total value, [ids])."""
    chosen, free_at, value = [], -1, 0
    for wid, start, finish, val in _by_finish(windows):
        if start >= free_at:
            chosen.append(wid)
            free_at = finish
            value += val
    return len(chosen), value, sorted(chosen)


def max_value_dp(windows):
    """Returns (best total value, [ids])."""
    order = _by_finish(windows)
    finishes = [w[2] for w in order]
    n = len(order)
    best = [0] * (n + 1)          # best[i]: best value using the first i windows
    prev = [0] * n
    for i, (_, start, _, val) in enumerate(order):
        prev[i] = _last_finish_at_most(finishes, start, i)
        best[i + 1] = max(best[i], best[prev[i]] + val)
    chosen, i = [], n
    while i > 0:
        if best[i] != best[i - 1]:
            chosen.append(order[i - 1][0])
            i = prev[i - 1]
        else:
            i -= 1
    return best[n], sorted(chosen)


def _last_finish_at_most(finishes, start, hi):
    """Number of windows among the first hi whose finish <= start (binary search)."""
    lo = 0
    while lo < hi:
        mid = (lo + hi) // 2
        if finishes[mid] <= start:
            lo = mid + 1
        else:
            hi = mid
    return lo


def brute_force(windows, limit=22):
    """Baseline: check all subsets. Returns (best count, best value). Refuses big inputs."""
    n = len(windows)
    if n > limit:
        raise ValueError(f"brute force refuses {n} windows (limit {limit})")
    order = sorted(windows, key=lambda w: (w[1], w[2]))
    best_count = best_value = 0

    def grow(i, last_finish, count, value):
        nonlocal best_count, best_value
        best_count = max(best_count, count)
        best_value = max(best_value, value)
        for j in range(i, n):
            if order[j][1] >= last_finish:
                grow(j + 1, order[j][2], count + 1, value + order[j][3])

    grow(0, -1, 0, 0)
    return best_count, best_value
