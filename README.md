# CAIN Studio Lab (preview)

> **CAIN-42 is real, and the evidence is public.** **On Christmas Eve, December 24, 2026, CAIN-42 was declared certified by Grokbot, an external AI auditor, for reproducibility and evidence integrity, for the seventh audit in a row.** Two outside reviewers, [Amanda](https://github.com/cainstudio/cain-42-external-review-ledger) (paid) and [Darla Brown](https://github.com/cainstudio/cain-43-independent-reproduction/tree/main/external_reproductions/2026-12-15-darla-brown), have also signed and published their own checks. Library security and overall: not certified. RSI: experimental. AGI: not established. The certificates cover the audited releases, not this repository. [Result and limits](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW/blob/main/AUDIT_SCAN_11.md)

**Find out whether a change really made your AI system better, and export proof that others can check.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

A small local tool, separate from the hosted [CAIN Studio](https://cainstudio.online/). It shows how we want experiments in Studio to work. **The hosted service does not have this workspace yet.** One Python file, nothing to install, Python 3.10 or newer on Linux or macOS.

```bash
git clone https://github.com/cainstudio/cain-studio-lab && cd cain-studio-lab
X=examples/change-making/experiment.json
python3 lab.py verify $X --rerun 20    # recheck the example we ran
python3 lab.py lineage examples        # compare generations
```
Expected last line of the first check: `PASS`.

## How it works
```mermaid
flowchart LR
  A["freeze: fix the plan, tasks and code"] --> B["run: every system, same tasks, seeds and limit"] --> C["report: compare and test"] --> D["verify: anyone rechecks it"]
```
| It makes sure that | How |
|---|---|
| The goalposts stay put | Plan, pass mark, tasks and code are hashed first. Any later change stops the tool |
| Systems do not see the answers | Each runs in a folder with only its own files, and without your environment variables |
| Comparisons are fair | Same tasks, seeds and work limit. Going over the limit scores nothing |
| More compute is not called better | The report warns when the winner used over 5% more work |
| Luck is not called progress | Needs 5 or more seeds, an interval above zero, p below 0.05 **and** your pass mark |
| Records hold together | Every answer is chained to the one before. `verify` recomputes every score |
| Generations can be traced | Each system names its parent; `lineage` lists them |

## The example says no
Three ways to find the fewest coins for an amount, with 300 steps of work allowed. We expected the planning method ("table") to beat random tries by 10 points. It did not:

| System | Solved | Work per task |
|---|---:|---:|
| random-tries | 77.2% | 300 |
| table | 76.7% | 203 |
| largest-first | 63.3% | 4 |

The table method is always right when it finishes, but the limit cuts it off on larger amounts. A score without a limit would have hidden that. [Full report](examples/change-making/out/report.md).

## Test your own system
Any program in any language can take part. It reads one line and prints one line:
```
in:   {"input": ..., "seed": 1, "budget": 300}
out:  {"answer": ..., "work": 120}
```
1. Copy `examples/change-making/` and delete its `out` folder.
2. Put your tasks in `tasks.jsonl`, one a line: `{"id": "t1", "input": ..., "expected": ...}`.
3. Edit `experiment.json`: the commands, seeds, limit, which two systems to compare, and the pass mark. List each system's files under `files`.
4. Run `freeze`, then `run`, `report` and `verify`.

## Limits
- **It does not stop a program that wants to cheat.** Programs run as ordinary programs on your computer and could search the disk for the answers. Only test code you trust.
- Each system reports its own work. The lab enforces the limit on that number, not on real processor use.
- The proof shows that the files fit together. Whoever holds them all could rebuild them. Publish the plan hash before you run if others need to know the plan came first.
- Answers must match exactly, as JSON. One planned comparison per experiment.
- The example was tried once while we built the tool. The published run came after a change that keeps systems away from the answers, and gave the same scores.
- `--rerun` expects systems that give the same answer every time, and a command such as `python3` that exists on your computer.

`python3 test_lab.py` tries 18 ways to break or cheat the tool (1 to 2 minutes). They cover changed plans, edited, removed and cut-off records, crashes, hangs and peeking at answers. One team and one AI model (Claude) wrote the tool and its tests. Nobody outside has reviewed it.

Part of [CAIN-42](https://github.com/cainstudio), by FIRME AI CORPORATION.
