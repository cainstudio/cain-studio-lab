# Fewest coins: does planning beat taking the largest coin?

**Question:** Does a system that works out smaller amounts first solve more tasks than random tries with the same work limit?

**NOT SUPPORTED:** table against random-tries: -0.6 points [-5.0, +3.3], pass mark 10, p = 0.688, 2 seeds up and 2 down.

| System | Solved | Work per task | Errors | Generation | Parent |
|---|---:|---:|---:|---:|---|
| random-tries | 77.2% | 300.0 | 0 | 0 | - |
| table | 76.7% | 202.9 | 0 | 1 | largest-first |
| largest-first | 63.3% | 4.0 | 0 | 0 | - |

30 tasks, 6 seeds, 540 answers. Limit: 300 units of work a task.

Plan frozen 2026-12-17T04:51:36Z by this computer's clock: `94a9b7c5019d8b12fbb21eff7dc76d73fbe4cbb8da158850379f199e6f9e9d48`. End of the answer log: `29c55de535ef3e2113fadd10e01e5450631918f38275ba053e1ad034258637e7`.

**What this does not show:** work is what each system reported. The proof shows that files fit together, not that they were made honestly: whoever holds all the files can rebuild them, unless the plan hash was published first.
