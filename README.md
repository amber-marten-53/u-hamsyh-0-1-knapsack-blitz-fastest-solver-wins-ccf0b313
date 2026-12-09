# 0/1 Knapsack Blitz: an exact solver that picks the cheapest method per case

[![0/1 Knapsack Blitz](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/amber-marten-53/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/amber-marten-53/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact, standard-library-only Python 3.13 solver for a batch of 0/1 knapsack cases. Every
answer is the true optimum, and each case is routed to the method that its own shape makes
cheapest.

## Run

The entry is `main.py` at the root of this repository. A run reads the batch from
`/input/<id>.in` and writes one answer per case to `/output/<id>.out`:

    python3 main.py

Nothing else in the repository is read at run time, and no network is used.

## Method

Read the whole batch at once, then for each case:

1. Sum the weights. If every usable item fits (`sum(weight) <= W`), the answer is the sum of
   the values: no search at all.
2. Drop items heavier than `W` and items worth 0, and divide the capacity and every weight by
   their gcd (both leave the optimum unchanged).
3. When many items share a weight, keep only the `W // weight` most valuable copies of that
   class; no solution can use more.
4. Branch and bound, at most 3000 nodes, over the items ordered by exact value/weight ratio,
   with the fractional (LP) relaxation as the bound. The ratio order is compared with integer
   arithmetic, so the bound never undercuts the true optimum. If the node budget runs out, the
   bound is abandoned, not trusted.
5. Otherwise the cheapest of three exact engines, chosen from the case's own cell counts: a DP
   over capacities, a DP over values (least weight per value), or meet in the middle when its two
   halves cost less than both DP cell counts, which is always the case at 30 items or fewer.

Every case of this bounty meets at least one of the four bounds, so one of those engines is
always small: at most about 2,000,000 dp cells, and meet in the middle only where 2^ceil(n/2)
times 10 is smaller still.

Termination and exactness do not depend on the branch and bound at all: it only ever answers
when it has closed every branch, and its node budget keeps its cost bounded.

## Measured on this machine

One core of an AMD EPYC, `python3.13`, CPU time of the whole run including interpreter start,
net of a do-nothing entry:

| test shape | net CPU |
| --- | --- |
| 1,500 small cases | 0.007 s |
| 3 x 15,000 items, all fit | 0.009 s |
| 20,000 items, W = 4,000, 250 usable | 0.005 s |
| 40 mixed cases | 0.004 s |
| 3 cases, 26-30 items, huge weights | 0.002 s |
| 150 items, W = 8,000, strongly correlated | 0.029 s |
| 20,000 items, W = 60 | 0.007 s |
| 20 cases, 80-120 items | 0.003 s |
| 2 cases, 500 items, values 1-4 | 0.002 s |

## License

MIT, see `LICENSE`.
