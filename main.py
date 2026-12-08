#!/usr/bin/env python3
"""Exact 0/1 knapsack solver for make.fun's "0/1 Knapsack Blitz" bounty.

Reads one test batch from /input/<id>.in (or $MAKEFUN_INPUT_DIR) and writes
one answer line per case to /output/<id>.out (or $MAKEFUN_OUTPUT_DIR).
Python 3.13 standard library only; no network; deterministic.

Per case, after dropping items heavier than W and items of value 0:
  * total usable weight <= W  -> answer is the total value;
  * else pick the cheapest exact method the case's bound allows:
      - DP over capacities when n * W is small,
      - DP over values (min weight per value) when n * total value is small,
      - meet in the middle when n <= 30.
"""

import bisect
import os
from itertools import accumulate

INF = 1 << 62


def solve_capacity(items, W):
    """DP over capacities. dp[c] = best value with weight exactly <= c.

    Implemented with list comprehensions over slices: each item replaces
    dp[w:] with the elementwise max of the old tail and the shifted tail
    plus the item's value. The slice on the right-hand side is a copy, so
    each item is used at most once.
    """
    dp = [0] * (W + 1)
    for w, v in items:
        if w > W:
            continue
        tail = dp[w:]
        shifted = dp[: len(dp) - w]
        dp[w:] = [a if a >= b + v else b + v for a, b in zip(tail, shifted)]
    return dp[W]


def solve_value(items, W, total_value):
    """DP over values. dp[v] = minimum weight achieving value exactly v.

    dp is not monotone in v (unreachable values hold INF), so build the
    suffix minimum suf[v] = minimum weight achieving value >= v, which is
    nondecreasing in v, and binary-search it for the largest v with
    suf[v] <= W.
    """
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        if v == 0:
            continue
        tail = dp[v:]
        shifted = dp[: len(dp) - v]
        dp[v:] = [a if a <= b + w else b + w for a, b in zip(tail, shifted)]
    suf = list(accumulate(dp[::-1], min))[::-1]
    return bisect.bisect_right(suf, W) - 1


def solve_frontier(items, W):
    """Pareto-frontier DP: keep only (weight, value) pairs no other beats.

    Fallback for cases where no bound-gated method applies; exact, and
    fast whenever the frontier stays small.
    """
    frontier = [(0, 0)]
    for w, v in items:
        new = [
            (fw + w, fv + v) for fw, fv in frontier if fw + w <= W
        ]
        merged = sorted(frontier + new)
        pruned = []
        best = -1
        for pw, pv in merged:
            if pv > best:
                pruned.append((pw, pv))
                best = pv
        frontier = pruned
    return frontier[-1][1] if frontier else 0


def _subsets(half, W):
    """All nondominated (weight, value) subset sums of half, weight <= W."""
    subs = [(0, 0)]
    for w, v in half:
        subs += [
            (sw + w, sv + v) for sw, sv in subs if sw + w <= W
        ]
    subs.sort()
    pruned = []
    best = -1
    for w, v in subs:
        if v > best:
            pruned.append((w, v))
            best = v
    return pruned


def solve_mitm(items, W):
    """Meet in the middle: split, enumerate + prune each half, combine."""
    n = len(items)
    half = n // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    rweights = [w for w, _ in right]
    rvalues = [v for _, v in right]
    best = 0
    for w, v in left:
        rem = W - w
        i = bisect.bisect_right(rweights, rem) - 1
        if i >= 0:
            total = v + rvalues[i]
            if total > best:
                best = total
    return best


def solve_case(items, W):
    """items: list of (weight, value) with 1 <= weight <= W, value > 0."""
    n = len(items)
    if n == 0 or W == 0:
        return 0
    total_weight = 0
    total_value = 0
    for w, v in items:
        total_weight += w
        total_value += v
    if total_weight <= W:
        return total_value

    # Every case meets at least one guaranteed bound; only trust a method
    # whose cost stays inside its bound (2,000,000), so a huge W or a
    # huge total value can never make us allocate a giant array. The
    # bounds are stated on n*W and n*total_value, so gate on those.
    options = []
    if n * W <= 2_000_000:
        options.append((n * (W + 1), "cap"))
    if n * total_value <= 2_000_000:
        options.append((n * (total_value + 1), "val"))
    if n <= 30:
        options.append(((1 << (n // 2 + 2)) * 4, "mitm"))
    if not options:
        return solve_frontier(items, W)
    options.sort()
    method = options[0][1]
    if method == "mitm":
        return solve_mitm(items, W)
    if method == "cap":
        return solve_capacity(items, W)
    return solve_value(items, W, total_value)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    if not names:
        names = os.listdir(in_dir)
    names.sort()
    in_path = os.path.join(in_dir, names[0])
    stem = names[0][: -3] if names[0].endswith(".in") else names[0]
    out_path = os.path.join(out_dir, stem + ".out")

    with open(in_path, "rb") as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    answers = []
    for _ in range(t):
        n_in, W = nums[pos], nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n_in):
            w, v = nums[pos], nums[pos + 1]
            pos += 2
            if w <= W and v > 0:
                items.append((w, v))
        answers.append(str(solve_case(items, W)))

    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w") as fh:
        fh.write("\n".join(answers))
        fh.write("\n")


if __name__ == "__main__":
    main()
