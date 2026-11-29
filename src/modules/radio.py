"""Module E: radio logs.

1. Phrase search: every start position of a phrase in the log, overlaps included.
   Primary:  KMP, O(N + m). The failure table tells us how far we can shift
             without re-reading log symbols.
   Baseline: naive scan, O(N m) in the worst case. Case 42-49 is built so the
             naive scan re-reads almost the whole phrase at most positions.

2. Report comparison: fewest insertions, deletions and replacements turning
   report_a into report_b, plus the edit script.
   Primary:  edit-distance DP, O(ab) time and space (space needed for the script).
   Baseline: Dijkstra on the same (a+1) x (b+1) grid, O(ab log(ab)).

3. Compact transmission: a prefix-free binary code with the smallest total
   length for the log.
   Primary:  Huffman coding with our heap, O(N + s log s) for s symbols.
   Baseline: fixed-width code, ceil(log2 s) bits per symbol.
"""

from src.structures import MinHeap


# ---------- phrase search ----------
def failure_table(phrase):
    fail = [0] * len(phrase)
    k = 0
    for i in range(1, len(phrase)):
        while k and phrase[i] != phrase[k]:
            k = fail[k - 1]
        if phrase[i] == phrase[k]:
            k += 1
        fail[i] = k
    return fail


def kmp_search(log, phrase):
    if not phrase:
        raise ValueError("empty phrase")
    fail = failure_table(phrase)
    found, k, m = [], 0, len(phrase)
    for i, symbol in enumerate(log):
        while k and symbol != phrase[k]:
            k = fail[k - 1]
        if symbol == phrase[k]:
            k += 1
        if k == m:
            found.append(i - m + 1)
            k = fail[k - 1]            # keep going so overlapping matches are found
    return found


def naive_search(log, phrase):
    if not phrase:
        raise ValueError("empty phrase")
    m = len(phrase)
    found = []
    for start in range(len(log) - m + 1):
        j = 0
        while j < m and log[start + j] == phrase[j]:
            j += 1
        if j == m:
            found.append(start)
    return found


# ---------- report comparison ----------
def edit_distance(a, b):
    """Returns (distance, script). Script steps: ('keep'|'replace'|'insert'|'delete', ...)."""
    rows, cols = len(a) + 1, len(b) + 1
    d = [[0] * cols for _ in range(rows)]
    for i in range(rows):
        d[i][0] = i
    for j in range(cols):
        d[0][j] = j
    for i in range(1, rows):
        ai, here, above = a[i - 1], d[i], d[i - 1]
        for j in range(1, cols):
            if ai == b[j - 1]:
                here[j] = above[j - 1]
            else:
                here[j] = 1 + min(above[j - 1], above[j], here[j - 1])
    return d[-1][-1], _walk_back(a, b, d)


def _walk_back(a, b, d):
    script, i, j = [], len(a), len(b)
    while i or j:
        if i and j and a[i - 1] == b[j - 1] and d[i][j] == d[i - 1][j - 1]:
            script.append(("keep", i - 1, a[i - 1])); i -= 1; j -= 1
        elif i and j and d[i][j] == d[i - 1][j - 1] + 1:
            script.append(("replace", i - 1, a[i - 1], b[j - 1])); i -= 1; j -= 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            script.append(("delete", i - 1, a[i - 1])); i -= 1
        else:
            script.append(("insert", i, b[j - 1])); j -= 1
    return script[::-1]


def apply_script(a, script):
    """Replays a script on report_a. Used by tests to prove the script is right."""
    out = []
    for step in script:
        if step[0] == "keep":
            out.append(step[2])
        elif step[0] == "replace":
            out.append(step[3])
        elif step[0] == "insert":
            out.append(step[2])
    return "".join(out)


def edit_distance_dijkstra(a, b):
    """Baseline: shortest path from (0, 0) to (a, b) on the edit grid."""
    rows, cols = len(a) + 1, len(b) + 1
    INF = float("inf")
    dist = [[INF] * cols for _ in range(rows)]
    dist[0][0] = 0
    heap = MinHeap()
    heap.push(0, (0, 0))
    while heap:
        cost, (i, j) = heap.pop()
        if cost > dist[i][j]:
            continue
        if i == rows - 1 and j == cols - 1:
            return cost
        moves = []
        if i < rows - 1:
            moves.append((i + 1, j, 1))
        if j < cols - 1:
            moves.append((i, j + 1, 1))
        if i < rows - 1 and j < cols - 1:
            moves.append((i + 1, j + 1, 0 if a[i] == b[j] else 1))
        for x, y, step in moves:
            if cost + step < dist[x][y]:
                dist[x][y] = cost + step
                heap.push(cost + step, (x, y))
    return dist[-1][-1]


# ---------- compact transmission ----------
def symbol_counts(log):
    counts = {}
    for symbol in log:
        counts[symbol] = counts.get(symbol, 0) + 1
    return counts


def huffman_code(log):
    """Returns (code dict symbol -> bit string, total payload bits)."""
    counts = symbol_counts(log)
    if len(counts) == 1:                       # one symbol still needs one bit
        (symbol, count), = counts.items()
        return {symbol: "0"}, count
    heap = MinHeap()
    for order, (symbol, count) in enumerate(sorted(counts.items())):
        heap.push((count, order), symbol)       # 'order' breaks ties the same way every run
    next_id = len(counts)
    while len(heap) > 1:
        (c1, _), left = heap.pop()
        (c2, _), right = heap.pop()
        heap.push((c1 + c2, next_id), (left, right))
        next_id += 1
    _, tree = heap.pop()
    code = {}

    def walk(node, prefix):
        if isinstance(node, str):
            code[node] = prefix
        else:
            walk(node[0], prefix + "0")
            walk(node[1], prefix + "1")

    walk(tree, "")
    total = sum(counts[s] * len(bits) for s, bits in code.items())
    return code, total


def fixed_width_bits(log, alphabet_size=38):
    width = max(1, (alphabet_size - 1).bit_length())
    return width, width * len(log)


def is_prefix_free(code):
    words = sorted(code.values())
    return all(not words[i + 1].startswith(words[i]) for i in range(len(words) - 1))
