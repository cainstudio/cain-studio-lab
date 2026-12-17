"""Writes tasks.jsonl: the fewest coins that make an amount, with odd coin sets. Answers come from a separate breadth-first search."""
import json, random
r = random.Random(7); seen = set()
with open("tasks.jsonl", "w") as f:
    while len(seen) < 30:
        coins = [1] + sorted(r.sample(range(3, 30), 3)); amount = r.randint(20, 90); k = (tuple(coins), amount)
        if k in seen: continue
        front, steps = {0}, 0
        while amount not in front: front = {x + c for x in front for c in coins if x + c <= amount}; steps += 1
        seen.add(k); f.write(json.dumps({"id": f"t{len(seen):02d}", "input": {"amount": amount, "coins": coins}, "expected": steps}) + "\n")
