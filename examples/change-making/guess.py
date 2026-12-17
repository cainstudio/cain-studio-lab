"""Control: random tries, with the same limit as everyone else."""
import json, random, sys
q = json.loads(sys.stdin.readline()); r = random.Random(f"{q['seed']}/{json.dumps(q['input'])}"); best, work = None, 0
while work < q["budget"]:
    n, k = q["input"]["amount"], 0
    while n > 0 and work < q["budget"]: n -= r.choice(q["input"]["coins"]); k += 1; work += 1
    if n == 0 and (best is None or k < best): best = k
print(json.dumps({"answer": best, "work": work}))
