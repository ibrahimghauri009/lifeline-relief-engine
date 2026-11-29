"""Module I: nearest sites and checksums.

Closest pair: two sites at the smallest squared Euclidean distance.
  Primary:  divide and conquer, O(n log n). Points are sorted by x once and by
            y once; each split keeps the y-order so the strip check is linear.
  Baseline: all pairs, O(n^2).

Checksum product: two long decimal numbers built from the crate serials.
How we build them (the brief leaves this to us): in crate_id order, the first
half of the serials are written one after another to form X, the second half
form Y. Each serial has 8 digits, so a 1,500-crate case gives numbers of about
6,000 digits.
  Primary:  Karatsuba, O(d^1.585), on lists of base-10,000 limbs (4 digits each).
  Baseline: schoolbook multiplication, O(d^2), on the same limbs.
Python's built-in big integers are only used in the tests to check the answer.
"""

BASE = 10_000
DIGITS = 4


# ---------- closest pair ----------
def squared(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def closest_pair(points):
    """points: list of (x, y). Returns (squared distance, (i, j)) with i < j."""
    if len(points) < 2:
        raise ValueError("need at least two sites")
    by_x = sorted(range(len(points)), key=lambda i: (points[i][0], points[i][1], i))
    by_y = sorted(range(len(points)), key=lambda i: (points[i][1], points[i][0], i))
    best = _closest(points, by_x, by_y)
    i, j = best[1]
    return best[0], (min(i, j), max(i, j))


def _closest(points, by_x, by_y):
    n = len(by_x)
    if n <= 3:
        best = (float("inf"), (-1, -1))
        for a in range(n):
            for b in range(a + 1, n):
                d = squared(points[by_x[a]], points[by_x[b]])
                pair = tuple(sorted((by_x[a], by_x[b])))
                if (d, pair) < best:
                    best = (d, pair)
        return best
    mid = n // 2
    left_set = set(by_x[:mid])
    mid_x = points[by_x[mid]][0]
    left_y = [i for i in by_y if i in left_set]
    right_y = [i for i in by_y if i not in left_set]
    best = min(_closest(points, by_x[:mid], left_y), _closest(points, by_x[mid:], right_y))
    strip = [i for i in by_y if (points[i][0] - mid_x) ** 2 < best[0]]
    for a in range(len(strip)):
        for b in range(a + 1, len(strip)):
            if (points[strip[b]][1] - points[strip[a]][1]) ** 2 >= best[0]:
                break                              # everything further up is too far
            d = squared(points[strip[a]], points[strip[b]])
            pair = tuple(sorted((strip[a], strip[b])))
            if (d, pair) < best:
                best = (d, pair)
    return best


def closest_pair_brute(points):
    best = (float("inf"), (-1, -1))
    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            d = squared(points[i], points[j])
            if d < best[0]:
                best = (d, (i, j))
    return best


# ---------- long numbers ----------
def serial_numbers(crates):
    """Returns the two decimal strings X and Y built from the serials."""
    serials = [str(c["serial"]) for c in sorted(crates, key=lambda c: c["id"])]
    half = len(serials) // 2
    return "".join(serials[:half]), "".join(serials[half:])


def to_limbs(text):
    """'123456789' -> [6789, 2345, 1] (least significant limb first)."""
    limbs = []
    for end in range(len(text), 0, -DIGITS):
        limbs.append(int(text[max(0, end - DIGITS):end]))
    return _trim(limbs)


def from_limbs(limbs):
    limbs = _trim(list(limbs))
    return str(limbs[-1]) + "".join(str(x).zfill(DIGITS) for x in reversed(limbs[:-1]))


def _trim(limbs):
    while len(limbs) > 1 and limbs[-1] == 0:
        limbs.pop()
    return limbs or [0]


def _carry(limbs):
    out, carry = [], 0
    for x in limbs:
        carry += x
        out.append(carry % BASE)
        carry //= BASE
    while carry:
        out.append(carry % BASE)
        carry //= BASE
    return _trim(out)


def _add(a, b):
    n = max(len(a), len(b))
    return _carry([(a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) for i in range(n)])


def _sub(a, b):
    """a - b, assuming a >= b."""
    out, borrow = [], 0
    for i in range(len(a)):
        x = a[i] - borrow - (b[i] if i < len(b) else 0)
        borrow = 1 if x < 0 else 0
        out.append(x + BASE if x < 0 else x)
    return _trim(out)


def schoolbook(a, b):
    """Limb lists in, limb list out."""
    out = [0] * (len(a) + len(b))
    for i, x in enumerate(a):
        if x == 0:
            continue
        carry = 0
        for j, y in enumerate(b):
            cur = out[i + j] + x * y + carry
            out[i + j] = cur % BASE
            carry = cur // BASE
        k = i + len(b)
        while carry:
            cur = out[k] + carry
            out[k] = cur % BASE
            carry = cur // BASE
            k += 1
    return _trim(out)


def karatsuba(a, b, cutoff=32):
    """Below 'cutoff' limbs the schoolbook method is faster, so we hand over to it."""
    if len(a) < cutoff or len(b) < cutoff:
        return schoolbook(a, b)
    half = max(len(a), len(b)) // 2
    a0, a1 = _trim(a[:half]), _trim(a[half:]) if len(a) > half else [0]
    b0, b1 = _trim(b[:half]), _trim(b[half:]) if len(b) > half else [0]
    low = karatsuba(a0, b0, cutoff)
    high = karatsuba(a1, b1, cutoff)
    mixed = _sub(_sub(karatsuba(_add(a0, a1), _add(b0, b1), cutoff), low), high)
    result = [0] * (len(a) + len(b) + 2)
    for i, x in enumerate(low):
        result[i] += x
    for i, x in enumerate(mixed):
        result[i + half] += x
    for i, x in enumerate(high):
        result[i + 2 * half] += x
    return _carry(result)


def multiply_text(x, y, method=karatsuba):
    return from_limbs(method(to_limbs(x), to_limbs(y)))
