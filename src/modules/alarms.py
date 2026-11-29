"""Module D: the emergency queue (which alarm to answer first).

Alarms arrive at ticks. At every tick we answer exactly one alarm, if any are
waiting: the most urgent one (priority 10 first). Ties go to the one that
arrived first, then the lower alarm id. When the arrivals stop we keep
answering one per tick until the backlog is empty.

Primary:  ten FIFO buckets, one per priority. Each release scans at most ten
          buckets, so the whole run is O(n + T) with a constant of ten.
Baseline: our binary heap keyed by (-priority, tick, id), O(n log n + T).
"""

from collections import deque

from src.structures import MinHeap


def release_with_buckets(incidents):
    """incidents: (alarm_id, tick, priority), ticks never decrease.
    Returns a list of (tick, alarm_id) in release order."""
    buckets = [deque() for _ in range(11)]       # index = priority
    waiting = 0
    order = []
    i, n = 0, len(incidents)
    tick = 0
    while i < n or waiting:
        while i < n and incidents[i][1] == tick:
            alarm_id, _, priority = incidents[i]
            buckets[priority].append(alarm_id)
            waiting += 1
            i += 1
        if waiting:
            for priority in range(10, 0, -1):
                if buckets[priority]:
                    order.append((tick, buckets[priority].popleft()))
                    waiting -= 1
                    break
        tick += 1
    return order


def release_with_heap(incidents):
    heap = MinHeap()
    order = []
    i, n = 0, len(incidents)
    tick = 0
    while i < n or len(heap):
        while i < n and incidents[i][1] == tick:
            alarm_id, arrived, priority = incidents[i]
            heap.push((-priority, arrived, alarm_id), alarm_id)
            i += 1
        if len(heap):
            _, alarm_id = heap.pop()
            order.append((tick, alarm_id))
        tick += 1
    return order


def waiting_stats(incidents, order):
    """How long alarms waited, overall and for the urgent ones (priority >= 8)."""
    arrived = {a: (t, p) for a, t, p in incidents}
    waits = [tick - arrived[a][0] for tick, a in order]
    urgent = [tick - arrived[a][0] for tick, a in order if arrived[a][1] >= 8]
    return {
        "mean_wait": round(sum(waits) / len(waits), 2) if waits else 0,
        "max_wait": max(waits, default=0),
        "urgent_mean_wait": round(sum(urgent) / len(urgent), 2) if urgent else 0,
        "last_release_tick": order[-1][0] if order else None,
    }
