"""Enumerate feasible decisions to produce the tier-S ground truth."""

from itertools import combinations, permutations


def cargo_best(crates, capacity):
    def visit(index, remaining, total):
        if index == len(crates):
            return total
        _, _, weight, value, _, _ = crates[index]
        best = visit(index + 1, remaining, total)
        if weight <= remaining:
            best = max(best, visit(index + 1, remaining - weight, total + value))
        return best

    return visit(0, capacity, 0)


def window_best(windows):
    ordered = sorted(windows, key=lambda row: (row[1], row[2]))

    def visit(index, previous_finish, count, value):
        if index == len(ordered):
            return count, value
        _, start, finish, reward = ordered[index]
        skip = visit(index + 1, previous_finish, count, value)
        if start < previous_finish:
            return skip
        take = visit(index + 1, finish, count + 1, value + reward)
        return max(skip[0], take[0]), max(skip[1], take[1])

    return visit(0, 0, 0, 0)


def drum_best(prices):
    def visit(remaining, smallest):
        if remaining == 0:
            return 0
        return max(prices[piece - 1] + visit(remaining - piece, piece)
                   for piece in range(smallest, remaining + 1)
                   if piece == remaining or remaining - piece >= piece)

    return visit(len(prices), 1)


def closed_length(points, tour):
    return sum(abs(points[u][0] - points[v][0]) + abs(points[u][1] - points[v][1])
               for u, v in zip(tour, tour[1:] + tour[:1]))


def tour_best(points):
    return min(closed_length(points, (0,) + order)
               for order in permutations(range(1, len(points))))


def cover_best(nodes, edges, planted_size):
    for size in range(planted_size + 1):
        for nodes_chosen in combinations(range(nodes), size):
            chosen = set(nodes_chosen)
            if all(u in chosen or v in chosen for u, v in edges):
                return size
    raise ValueError("The planted sensor cover is invalid")
