"""Small data structures we wrote ourselves so no library hides the core work.

MinHeap is used by Dijkstra (module B), the heap baseline of the alarm queue
(module D), Huffman coding and the grid-Dijkstra baseline (module E).
DisjointSet is used by Kruskal (module F).
"""


class MinHeap:
    """Binary min-heap of (key, item) pairs. Keys are compared as tuples or numbers."""

    def __init__(self):
        self._data = []

    def __len__(self):
        return len(self._data)

    def push(self, key, item=None):
        data = self._data
        data.append((key, item))
        i = len(data) - 1
        while i > 0:
            parent = (i - 1) // 2
            if data[i][0] < data[parent][0]:
                data[i], data[parent] = data[parent], data[i]
                i = parent
            else:
                break

    def peek(self):
        if not self._data:
            raise IndexError("peek from empty heap")
        return self._data[0]

    def pop(self):
        data = self._data
        if not data:
            raise IndexError("pop from empty heap")
        top = data[0]
        last = data.pop()
        if data:
            data[0] = last
            i, n = 0, len(data)
            while True:
                left = 2 * i + 1
                if left >= n:
                    break
                child = left
                if left + 1 < n and data[left + 1][0] < data[left][0]:
                    child = left + 1
                if data[child][0] < data[i][0]:
                    data[i], data[child] = data[child], data[i]
                    i = child
                else:
                    break
        return top


class DisjointSet:
    """Union-find with path halving and union by size."""

    def __init__(self, items):
        self.parent = {x: x for x in items}
        self.size = {x: 1 for x in items}

    def find(self, x):
        parent = self.parent
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        return True
