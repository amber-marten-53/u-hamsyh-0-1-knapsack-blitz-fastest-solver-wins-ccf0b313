"""Exact 0/1 knapsack over a batch of cases.

Reads /input/<id>.in and writes one exact maximum total value per case to /output/<id>.out.
Standard library only. Each case is solved by the cheapest exact method its shape allows:
the sum when everything fits, a branch and bound with an exact fractional bound, meet in the
middle for few items, or one dp array over whichever of capacity and value is smaller.

Every engine here is exact: nothing is pruned without a proof, and a bound that cannot be
trusted is never used to cut a branch.
"""

import os
from bisect import bisect_right
from math import gcd
from operator import itemgetter

INF = 1 << 62
# ratio key scale: v * RS // w orders rational values v/w exactly for w <= 10**12, since
# two distinct such ratios differ by >= 1/(w1*w2) >= 10**-24 and RS * 10**-24 >> 1.
RS = 1 << 90
GA, GB = itemgetter(0), itemgetter(1)


def _cap(items, W):
    """max value with total weight <= W: one dp array over capacities."""
    dp = [0]
    W1 = W + 1
    for wt, v in items:
        n = len(dp)
        nl = n + wt
        if nl > W1:
            nl = W1
        if nl > n:
            dp.extend([dp[-1]] * (nl - n))
        # dp[c] = max(value without this item, value with it) over reachable capacities
        dp[wt:] = list(map(max, dp[wt:], map(v.__add__, dp)))
    return dp[-1]


def _val(items, W):
    """max value: one dp array over values, holding the least weight for each value."""
    dp = [0]
    for wt, v in items:
        cand = [wt] * v
        cand.extend(map(wt.__add__, dp))
        if len(cand) > len(dp):
            dp.extend([INF] * (len(cand) - len(dp)))
        dp = list(map(min, dp, cand))
    V = len(dp) - 1
    while dp[V] > W:
        V -= 1
    return V


def _mitm(items, W):
    """meet in the middle: enumerate both halves, join the best pair on weight."""
    h = len(items) >> 1
    A = [(0, 0)]
    for wt, v in items[:h]:
        A += [(w + wt, t + v) for w, t in A if w + wt <= W]
    B = [(0, 0)]
    for wt, v in items[h:]:
        B += [(w + wt, t + v) for w, t in B if w + wt <= W]
    A.sort()
    ws = []
    vs = []
    best = -1
    for w, t in A:
        if t > best:
            best = t
            ws.append(w)
            vs.append(t)
    ans = 0
    for w, t in B:
        i = bisect_right(ws, W - w) - 1
        if i >= 0:
            t += vs[i]
            if t > ans:
                ans = t
    return ans


def _bnb(items, W, budget):
    """branch and bound over items sorted by exact value/weight ratio.

    Returns the optimum, or -1 when it needed more than `budget` nodes, so the caller can
    fall back to a method with a known cost. The bound is the fractional (LP) optimum of
    the remaining items under the remaining capacity, floored: always a true upper bound.
    """
    n = len(items)
    it = sorted(items, key=lambda t: -(t[1] * RS // t[0]))
    Wk = [0] * (n + 1)
    Vk = [0] * (n + 1)
    tw = 0
    tv = 0
    k = 1
    for w, v in it:
        tw += w
        tv += v
        Wk[k] = tw
        Vk[k] = tv
        k += 1
    best = 0
    cap = W
    for w, v in it:
        if w <= cap:
            cap -= w
            best += v
    n1 = n + 1
    nodes = 0
    stack = [(0, W, 0)]
    pop = stack.pop
    push = stack.append
    while stack:
        i, cap, val = pop()
        nodes += 1
        if nodes > budget:
            return -1
        if val > best:
            best = val
        if i >= n or cap <= 0:
            continue
        j = bisect_right(Wk, cap + Wk[i], i, n1) - 1
        if j >= n:
            ub = val + Vk[n] - Vk[i]
        else:
            wj, vj = it[j]
            ub = val + (Vk[j] - Vk[i]) + (cap - (Wk[j] - Wk[i])) * vj // wj
        if ub <= best:
            continue
        w, v = it[i]
        if w <= cap:
            push((i + 1, cap, val))
            push((i + 1, cap - w, val + v))
        else:
            push((i + 1, cap, val))
    return best


def _cap_copies(items, W):
    """drop the copies of a weight class no solution can use (at most W//w of them)."""
    d = {}
    for wt, v in items:
        if wt in d:
            d[wt].append(v)
        else:
            d[wt] = [v]
    out = []
    cut = False
    for wt, vals in d.items():
        keep = W // wt
        if len(vals) > keep:
            vals.sort(reverse=True)
            del vals[keep:]
            cut = True
        for v in vals:
            out.append((wt, v))
    return out, cut


def solve(ws, vs, W):
    """exact maximum total value for one case."""
    num = len(ws)
    sw = sum(ws)
    if sw <= W:
        return sum(vs)
    sv = sum(vs)
    if num >= 256 and max(ws) <= W:
        pairs = list(zip(ws, vs))
    else:
        pairs = [(w, v) for w, v in zip(ws, vs) if w <= W]
        if len(pairs) != num:
            sw = sum(map(GA, pairs))
            sv = sum(map(GB, pairs))
            if sw <= W:
                return sv
    n = len(pairs)
    if n == 0:
        return 0

    g = 0
    for wt, v in pairs:
        g = gcd(g, wt)
        if g == 1:
            break
    if g > 1:
        W //= g
        pairs = [(wt // g, v) for wt, v in pairs]
        sw //= g

    if n >= 32 and n * (W if W < sw else sw) > 100000:
        pairs, cut = _cap_copies(pairs, W)
        if cut:
            n = len(pairs)
            sw = sum(map(GA, pairs))
            sv = sum(map(GB, pairs))
            if sw <= W:
                return sv

    cc = n * (W if W < sw else sw)
    cv = n * sv
    if n <= 34:
        mi = (1 << ((n + 1) >> 1)) * 10
        est = mi if mi < cc else cc
        if cv < est:
            est = cv
    else:
        mi = -1
        est = cc if cc < cv else cv

    if est > 20000 and n <= 4000:
        r = _bnb(pairs, W, 3000)
        if r >= 0:
            return r

    if mi > 0 and mi < cc and mi < cv:
        return _mitm(pairs, W)
    if cv < cc:
        return _val(pairs, W)
    return _cap(pairs, W)


def main():
    src = "/input"
    name = os.listdir(src)[0]
    with open(os.path.join(src, name), "rb") as f:
        a = list(map(int, f.read().split()))
    t = a[0]
    i = 1
    out = []
    for _ in range(t):
        num = a[i]
        W = a[i + 1]
        i += 2
        end = i + num + num
        out.append(solve(a[i:end:2], a[i + 1:end:2], W))
        i = end
    with open(os.path.join("/output", name[:-3] + ".out"), "wb") as f:
        f.write(("\n".join(map(str, out)) + "\n").encode())


main()
