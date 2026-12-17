"""Generation 1: builds the best answer for every smaller amount first. Stops if it runs out of budget."""
import json, sys
q = json.loads(sys.stdin.readline()); best, work = [0], 0
for a in range(1, q["input"]["amount"] + 1):
    o = []
    for c in q["input"]["coins"]:
        work += 1
        if c <= a and best[a - c] is not None: o.append(best[a - c] + 1)
    best.append(min(o) if o else None)
    if work + len(q["input"]["coins"]) > q["budget"]: break
print(json.dumps({"answer": best[-1] if len(best) == q["input"]["amount"] + 1 else None, "work": work}))
