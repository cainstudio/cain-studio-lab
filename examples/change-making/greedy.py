"""Generation 0: always take the largest coin that fits."""
import json, sys
q = json.loads(sys.stdin.readline()); n, work = q["input"]["amount"], 0; used = 0
for c in sorted(q["input"]["coins"], reverse=True):
    work += 1; used += n // c; n %= c
print(json.dumps({"answer": used if n == 0 else None, "work": work}))
