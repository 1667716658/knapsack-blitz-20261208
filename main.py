"""Exact 0/1 knapsack solver for the make.fun knapsack-blitz bounty.

The grader mounts one batch file at /input/<id>.in; this program writes one
optimal total value per case, one per line, to /output/<id>.out.

Every case is guaranteed to satisfy at least one tractable bound, so per case
we estimate the cost of three exact methods and run the cheapest:

* capacity DP  -- O(n * W),        good when n * W is small;
* value DP     -- O(n * total V),  good when n * total V is small;
* meet-in-the-middle -- O(2^(n/2)), good when n <= 30ish,

after the trivial check that everything usable already fits.  The DPs pack
one cell per lane of a Python big integer (SWAR), turning each item update
into a handful of C-level big-integer operations instead of a Python loop
over every cell.  When n is large, items sharing a weight (or a value) are
grouped, trimmed to the ones that can ever be taken, and binary-split into
bundles, which keeps the DP exact while cutting the item count sharply.
"""

import os
from bisect import bisect_right


def _bundle(items, cap, total_value, by_weight):
    """Group items by equal weight (or equal value) and binary-split.

    Within a weight group only the highest values can ever be chosen, and at
    most cap // w of them fit; taking k of them is worth the sum of the k
    best, whose marginal values are non-increasing, so binary splitting the
    group into bundles of 1, 2, 4, ... items preserves every achievable
    (weight, value) pair that matters.  The value-keyed variant is symmetric.
    """
    groups = {}
    for w, v in items:
        groups.setdefault(w if by_weight else v, []).append(v if by_weight else w)
    bundles = []
    for key, rest in groups.items():
        if by_weight:
            rest.sort(reverse=True)
            del rest[cap // key:]
        else:
            rest.sort()
            del rest[total_value // key:]
        prefix = [0]
        for x in rest:
            prefix.append(prefix[-1] + x)
        done, take = 0, 1
        while done < len(rest):
            take = min(take, len(rest) - done)
            other = prefix[done + take] - prefix[done]
            bundles.append((key * take, other) if by_weight else (other, key * take))
            done += take
            take <<= 1
    return bundles


def _lanes(count, bound):
    """SWAR lane layout: `count` cells in one big integer.

    Each lane is a whole number of bytes wide enough to hold any cell value
    plus a spare guard bit above it, so lane-wise add / max / min reduce to
    a few big-integer operations with no carries leaking between lanes.
    Returns (lane width in bits, a 1 in every lane, the guard bit of every
    lane, a mask covering all lanes).
    """
    width = ((bound.bit_length() + 8) // 8) * 8
    lane_bytes = width // 8
    ones = int.from_bytes((b"\x01" + b"\x00" * (lane_bytes - 1)) * count, "little")
    guard = int.from_bytes((1 << (width - 1)).to_bytes(lane_bytes, "little") * count,
                           "little")
    return width, ones, guard, (1 << (width * count)) - 1


def _dp_by_capacity(items, cap):
    """dp[c] = best value with weight at most c; answer is dp[cap]."""
    if len(items) * (cap + 1) <= 20000:
        dp = [0] * (cap + 1)
        for w, v in items:
            if w <= cap:
                dp[w:] = list(map(max, dp[w:], [x + v for x in dp[:cap + 1 - w]]))
        return dp[cap]
    bound = sum(v for _, v in items) + max(v for _, v in items)
    width, ones, guard, full = _lanes(cap + 1, bound)
    lane_mask = (1 << width) - 1
    dp = 0
    for w, v in items:
        if w > cap:
            continue
        shifted = ((dp + v * ones) << (w * width)) & full
        # Guard bit of (dp|guard)-shifted is set exactly where dp >= shifted;
        # expand those bits into a per-lane select mask for the lane-wise max.
        ge = ((dp | guard) - shifted) & guard
        mask = (ge >> (width - 1)) * lane_mask
        dp = (dp & mask) | (shifted & ~mask)
    return (dp >> (cap * width)) & lane_mask


def _dp_by_value(items, cap, total_value):
    """dp[v] = least weight achieving value v (cap+1 = unreachable)."""
    inf = cap + 1
    if len(items) * (total_value + 1) <= 20000:
        dp = [inf] * (total_value + 1)
        dp[0] = 0
        for w, v in items:
            dp[v:] = list(map(min, dp[v:],
                              [x + w if x <= cap else inf
                               for x in dp[:total_value + 1 - v]]))
        return max(v for v in range(total_value + 1) if dp[v] <= cap)
    bound = inf + max(w for w, _ in items)
    width, ones, guard, full = _lanes(total_value + 1, bound)
    lane_mask = (1 << width) - 1
    inf_lanes = inf * ones
    dp = inf_lanes & ~lane_mask  # lane 0 is 0, every other lane is inf
    low_fill = {}
    for w, v in items:
        fill = low_fill.get(v)
        if fill is None:
            fill = inf_lanes & ((1 << (v * width)) - 1)
            low_fill[v] = fill
        shifted = (((dp + w * ones) << (v * width)) & full) | fill
        ge = ((dp | guard) - shifted) & guard
        mask = (ge >> (width - 1)) * lane_mask
        dp = (shifted & mask) | (dp & ~mask)
    for value in range(total_value, -1, -1):
        if ((dp >> (value * width)) & lane_mask) <= cap:
            return value
    return 0


def _meet_in_middle(items, cap):
    half = len(items) // 2

    def subsets(part):
        pairs = [(0, 0)]
        for w, v in part:
            pairs += [(pw + w, pv + v) for pw, pv in pairs if pw + w <= cap]
        return pairs

    # Pareto frontier of the right half: weight ascending, value strictly up.
    frontier, best_value = [], -1
    for w, v in sorted(subsets(items[half:])):
        if v > best_value:
            frontier.append((w, v))
            best_value = v
    weights = [w for w, _ in frontier]
    return max(v + frontier[bisect_right(weights, cap - w) - 1][1]
               for w, v in subsets(items[:half]))


def _solve_case(items, cap):
    if not items or cap == 0:
        return 0
    total_weight = sum(w for w, _ in items)
    total_value = sum(v for _, v in items)
    if total_weight <= cap:
        return total_value
    n = len(items)
    options = []
    if cap <= 4_000_000:
        options.append((n * (cap + 1), 0))
    if total_value <= 4_000_000:
        options.append((n * (total_value + 1), 1))
    if n <= 40:
        options.append(((1 << ((n + 1) // 2)) * 4, 2))
    if not options:  # outside the stated bounds; still exact, just slower
        return _meet_in_middle(items, cap)
    kind = min(options)[1]
    if kind == 0:
        if n > 1000:
            items = _bundle(items, cap, total_value, by_weight=True)
        return _dp_by_capacity(items, cap)
    if kind == 1:
        if n > 1000:
            items = _bundle(items, cap, total_value, by_weight=False)
        return _dp_by_value(items, cap, total_value)
    return _meet_in_middle(items, cap)


def solve(data):
    numbers = iter(map(int, data.split()))
    try:
        cases = next(numbers)
    except StopIteration:
        return ""
    answers = []
    for _ in range(cases):
        n, cap = next(numbers), next(numbers)
        items = []
        for _ in range(n):
            w, v = next(numbers), next(numbers)
            if v and w <= cap:
                items.append((w, v))
        answers.append(str(_solve_case(items, cap)))
    return "\n".join(answers) + "\n"


def main():
    name = next(n for n in os.listdir("/input") if n.endswith(".in"))
    with open(os.path.join("/input", name), "rb") as handle:
        data = handle.read()
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", name[:-3] + ".out"), "w") as handle:
        handle.write(solve(data))


if __name__ == "__main__":
    main()
