"""Module G: chains and cuts.

Matrix chain: matrices M1..Mn where Mi is dims[i-1] x dims[i]. Choose the
bracketing with the fewest scalar multiplications (p x q times q x r costs pqr).
  Primary:  interval DP, O(n^3) time, O(n^2) space.
  Baseline: greedy, always multiply the adjacent pair that is cheapest right
            now, O(n^2). Local choices can make later products expensive.

Drum cutting: a drum of length L, prices[j - 1] for a piece of length j.
Cut it to get the highest total price.
  Primary:  rod-cutting DP, O(L^2).
  Baseline: greedy, keep cutting the piece with the best price per metre that
            still fits, O(L log L).
"""


def matrix_chain(dims):
    """Returns (min cost, bracketing string like ((M1M2)M3))."""
    n = len(dims) - 1
    cost = [[0] * n for _ in range(n)]
    split = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            best, best_k = None, i
            for k in range(i, j):
                c = cost[i][k] + cost[k + 1][j] + dims[i] * dims[k + 1] * dims[j + 1]
                if best is None or c < best:
                    best, best_k = c, k
            cost[i][j], split[i][j] = best, best_k
    return cost[0][n - 1], _brackets(split, 0, n - 1)


def _brackets(split, i, j):
    if i == j:
        return f"M{i + 1}"
    k = split[i][j]
    return f"({_brackets(split, i, k)}{_brackets(split, k + 1, j)})"


def chain_greedy(dims):
    """Baseline. Returns (cost, bracketing)."""
    shapes = [(dims[i], dims[i + 1], f"M{i + 1}") for i in range(len(dims) - 1)]
    total = 0
    while len(shapes) > 1:
        pick = min(range(len(shapes) - 1),
                   key=lambda i: (shapes[i][0] * shapes[i][1] * shapes[i + 1][1], i))
        p, q, left = shapes[pick]
        _, r, right = shapes[pick + 1]
        total += p * q * r
        shapes[pick:pick + 2] = [(p, r, f"({left}{right})")]
    return total, shapes[0][2]


def rod_cutting(prices):
    """Returns (best price, list of piece lengths)."""
    L = len(prices)
    best = [0] * (L + 1)
    first = [0] * (L + 1)
    for length in range(1, L + 1):
        for piece in range(1, length + 1):
            value = prices[piece - 1] + best[length - piece]
            if value > best[length]:
                best[length], first[length] = value, piece
    pieces, length = [], L
    while length:
        pieces.append(first[length])
        length -= first[length]
    return best[L], sorted(pieces, reverse=True)


def rod_greedy(prices):
    """Baseline. Returns (price, pieces)."""
    order = sorted(range(1, len(prices) + 1),
                   key=lambda j: (_Ratio(prices[j - 1], j), -j))
    left, total, pieces = len(prices), 0, []
    for j in order:
        while j <= left:
            total += prices[j - 1]
            pieces.append(j)
            left -= j
    return total, pieces


class _Ratio:
    """Orders price/length from high to low with integer cross-multiplication."""
    __slots__ = ("price", "length")

    def __init__(self, price, length):
        self.price, self.length = price, length

    def __lt__(self, other):
        return self.price * other.length > other.price * self.length

    def __eq__(self, other):
        return self.price * other.length == other.price * self.length
