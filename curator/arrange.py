"""Put pins in an order where no two neighbors are in the same group.

A group is a topic or a color bucket. The board is a grid read left to right, top to bottom,
and pin i's neighbors are the one to its left (unless it starts a row) and the one above it.
Pinterest's real layout is a masonry grid with uneven heights, so "above" is close but not exact.

The first pass fills one slot at a time with the group furthest behind its fair share (a group
with 30 of 300 pins should get about one slot in ten) that doesn't match the left or upper
neighbor. Small groups end up spread down the whole board instead of left for the end. A second
pass swaps slots wherever that removes a clash. Then each group's pins go back into its slots in
their original order, so newer pins stay near the top. If one group is more than about half the
board, some clashes can't be avoided, and the count says so.
"""
from collections import OrderedDict


def neighbors(i: int, columns: int) -> list[int]:
    out = []
    if i % columns:
        out.append(i - 1)
    if i >= columns:
        out.append(i - columns)
    return out


def clashes(order, key, columns: int) -> int:
    return sum(1 for i in range(len(order)) for j in neighbors(i, columns)
               if key(order[i]) == key(order[j]))


def _local(seq, i, columns):
    """Clashes that involve slot i (with its left/upper and right/lower neighbors)."""
    n, out = len(seq), 0
    for j in neighbors(i, columns):
        out += seq[i] == seq[j]
    for j in (i + 1, i + columns):
        if j < n and i in neighbors(j, columns):
            out += seq[i] == seq[j]
    return out


def _repair(seq, columns):
    """Swap slots while a swap lowers the clash count."""
    improved = True
    while improved:
        improved = False
        for i in range(len(seq)):
            if not _local(seq, i, columns):
                continue
            for j in range(len(seq)):
                if seq[i] == seq[j]:
                    continue
                cost = _local(seq, i, columns) + _local(seq, j, columns)
                seq[i], seq[j] = seq[j], seq[i]
                if _local(seq, i, columns) + _local(seq, j, columns) < cost:
                    improved = True
                    break
                seq[i], seq[j] = seq[j], seq[i]
    return seq


def arrange(items, key, columns: int = 5):
    piles: "OrderedDict[str, list]" = OrderedDict()
    for it in items:
        piles.setdefault(key(it), []).append(it)
    n = len(items)
    total = {k: len(v) for k, v in piles.items()}
    used = dict.fromkeys(piles, 0)

    seq = []
    for i in range(n):
        banned = {seq[j] for j in neighbors(i, columns)}
        left = [k for k in piles if used[k] < total[k]]
        ok = [k for k in left if k not in banned] or left
        # how far behind its fair share each group is at this slot
        pick = max(ok, key=lambda k: ((i + 1) * total[k] / n - used[k], total[k] - used[k]))
        seq.append(pick)
        used[pick] += 1

    _repair(seq, columns)
    plan = [piles[k].pop(0) for k in seq]
    # the fill can do worse than a board that was already fine, so only move pins when it helps
    return plan if clashes(plan, key, columns) < clashes(items, key, columns) else list(items)
