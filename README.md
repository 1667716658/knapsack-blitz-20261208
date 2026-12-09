# 0/1 Knapsack Blitz: Fastest Solver Wins

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/1667716658/knapsack-blitz-20261208/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/1667716658/knapsack-blitz-20261208/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Entry for https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313 (deadline 2026-12-11T22:00:00Z, $2 pool, 3 paid places, entry fee field empty).

`main.py` (Python 3.13, standard library only) reads the single batch file in `/input` and writes one exact optimum per case to the matching file in `/output`. Per case it drops unusable and zero-value items, answers directly when everything usable fits, and otherwise picks the cheapest exact method among a capacity DP, a value DP and meet-in-the-middle. Large DPs pack one cell per lane of a big integer (SWAR), so each item is a few C-level big-integer operations; very large item counts are first grouped by equal weight/value and binary-split.

Checked locally (Python 3.12): all 4 public examples match (practice example about 29 ms), 300 random batches match brute force, the packed SWAR DPs match plain DPs on 30 medium cases each, and synthetic batches shaped like the stated bounds (capacity DP, value DP, meet-in-the-middle, everything-fits) each run in under 40 ms locally.

MIT licensed; see `LICENSE`.
