#!/usr/bin/env python3
"""CAIN Studio Lab (preview): fair experiments on any program, with proof you can export. Standard library only.

  lab.py freeze  EXPERIMENT.json      fix the plan and every file it names, before results exist
  lab.py run     EXPERIMENT.json      run every system on the same tasks, seeds and limits (continues where it stopped)
  lab.py report  EXPERIMENT.json      compare, test, and write report.md, report.html and the proof
  lab.py verify  EXPERIMENT.json      recheck a finished experiment from its files [--rerun N: also run N answers again]
  lab.py lineage DIR                  show every experiment under DIR by generation

A system is any command. It reads one JSON line {"input":..., "seed":..., "budget":...} and prints one JSON line
{"answer":..., "work":...}. It runs in a separate folder holding only "files", without the tasks, the expected answers
or anything listed under "hidden". "work" is what it says it used, in units you choose."""
import argparse, hashlib, html, json, os, random, shutil, subprocess, sys, tempfile, time
canon = lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
class Stop(Exception): pass

def load(path):
    with open(path, encoding="utf-8") as f: e = json.load(f)
    for k in ("name", "question", "tasks", "systems", "seeds", "budget", "timeout_seconds", "compare", "files"):
        if k not in e: raise Stop(f"the experiment file has no '{k}'")
    for k in ("system", "baseline", "pass_mark_points"):
        if k not in e["compare"]: raise Stop(f"'compare' has no '{k}'")
    for s in (e["compare"]["system"], e["compare"]["baseline"]):
        if s not in e["systems"]: raise Stop(f"no system is called '{s}'")
    if len(set(e["seeds"])) < 5: raise Stop("use at least 5 different seeds")
    d = os.path.dirname(os.path.abspath(path)); return e, d, os.path.join(d, "out")

def hashes(e, d, path):
    out = {}
    for f in sorted({os.path.basename(path), e["tasks"], *e["files"], *e.get("hidden", [])}):
        p = os.path.realpath(os.path.join(d, f))
        if not p.startswith(os.path.realpath(d) + os.sep): raise Stop(f"{f} is outside the experiment folder")
        with open(p, "rb") as h: out[f] = sha(h.read())
    return out

def tasks(e, d):
    with open(os.path.join(d, e["tasks"]), encoding="utf-8") as f: t = [json.loads(l) for l in f if l.strip()]
    if len({x["id"] for x in t}) != len(t): raise Stop("two tasks share an id")
    if len({canon(x["input"]) for x in t}) != len(t): raise Stop("two tasks have the same input")
    return t

def check_frozen(e, d, o, path):
    try:
        with open(os.path.join(o, "frozen.json")) as f: z = json.load(f)
    except FileNotFoundError: raise Stop("freeze the plan first")
    now = hashes(e, d, path); bad = [f for f in set(now) | set(z["files"]) if now.get(f) != z["files"].get(f)]
    if bad: raise Stop("changed since the plan was frozen: " + ", ".join(sorted(bad)))
    return z

def freeze(path):
    e, d, o = load(path); tasks(e, d); p = os.path.join(o, "frozen.json")
    if os.path.exists(p): check_frozen(e, d, o, path); print("already frozen, nothing has changed"); return
    os.makedirs(o, exist_ok=True); z = {"files": hashes(e, d, path), "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(p, "w") as f: f.write(canon(z) + "\n")
    print("plan frozen:", sha(canon(z["files"]))); print("Publish this hash or the files now if others should be able to confirm that the plan came first.")

def room(e, d):
    """A fresh folder with the systems' files and nothing else."""
    t = tempfile.TemporaryDirectory(prefix="cain-lab-")
    for f in e["files"]:
        if f == e["tasks"] or f in e.get("hidden", []): raise Stop(f"{f} would show the systems the answers")
        os.makedirs(os.path.dirname(os.path.join(t.name, f)), exist_ok=True); shutil.copy(os.path.join(d, f), os.path.join(t.name, f))
    return t

def ask(e, d, system, task, seed):
    """One permitted action: this command, this input, these limits. The expected answer stays here."""
    q = canon({"input": task["input"], "seed": seed, "budget": e["budget"]}); t = time.perf_counter(); ans, work, err = None, None, None
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"}  # none of your keys or settings
    try:
        r = subprocess.run(e["systems"][system]["command"], input=q + "\n", capture_output=True, text=True, cwd=d, env=env, timeout=e["timeout_seconds"])
        if r.returncode: err = f"exit code {r.returncode}"
        else:
            a = json.loads(r.stdout.strip().splitlines()[-1]); ans, work = a["answer"], a["work"]
            if isinstance(work, bool) or not isinstance(work, (int, float)) or work < 0: err, work = "no valid work count", None
            elif work > e["budget"]: err = "over budget"
    except subprocess.TimeoutExpired: err = "time limit"
    except (ValueError, KeyError, IndexError, TypeError): err = "unreadable answer"
    return {"system": system, "task": task["id"], "seed": seed, "answer": ans, "work": work, "error": err, "seconds": round(time.perf_counter() - t, 4)}

def read_log(o):
    """Returns the rows, or stops at the first line that does not follow from the one before it."""
    rows, head = [], "0" * 64
    try:
        with open(os.path.join(o, "log.jsonl"), encoding="utf-8") as f:
            for i, l in enumerate(f, 1):
                try: r = json.loads(l)
                except ValueError: raise Stop(f"log line {i} is damaged")
                h = r.pop("hash", None)
                if r.get("prev") != head or sha(canon(r)) != h: raise Stop(f"log line {i} was changed, removed or added")
                head = h; rows.append(r)
    except FileNotFoundError: pass
    return rows, head

def run(path):
    e, d, o = load(path); z = check_frozen(e, d, o, path); T = tasks(e, d); head = sha(canon(z["files"]))
    rows, last = read_log(o); done = {(r["system"], r["task"], r["seed"]) for r in rows}
    jobs = [(s, t, k) for k in e["seeds"] for t in T for s in e["systems"]]; todo = [j for j in jobs if (j[0], j[1]["id"], j[2]) not in done]
    with room(e, d) as w, open(os.path.join(o, "log.jsonl"), "a", encoding="utf-8") as f:
        for i, (s, t, k) in enumerate(todo, 1):
            r = ask(e, w, s, t, k); r.update(prev=last, plan=head); last = sha(canon(r)); f.write(canon({**r, "hash": last}) + "\n"); f.flush()
            if i % 200 == 0: print(f"{i} of {len(todo)}", flush=True)
    print(f"{len(jobs)} answers recorded ({len(todo)} new)")

def score(e, d, path, o):
    z = check_frozen(e, d, o, path); T = {t["id"]: t for t in tasks(e, d)}; rows, head = read_log(o); want = {(s, t, k) for s in e["systems"] for t in T for k in e["seeds"]}
    got = [(r["system"], r["task"], r["seed"]) for r in rows]; plan = sha(canon(z["files"]))
    if len(got) != len(set(got)) or set(got) != want: raise Stop(f"expected each of {len(want)} answers once, found {len(got)}")
    if any(r["plan"] != plan for r in rows): raise Stop("some answers belong to another plan")
    S = {s: {k: 0.0 for k in e["seeds"]} for s in e["systems"]}; W, E = {s: 0 for s in S}, {s: 0 for s in S}; sec = {s: 0.0 for s in S}
    for r in rows:
        ok = r["error"] is None and canon(r["answer"]) == canon(T[r["task"]]["expected"])
        S[r["system"]][r["seed"]] += 100 * ok / len(T); W[r["system"]] += r["work"] or 0; E[r["system"]] += r["error"] is not None; sec[r["system"]] += r["seconds"]
    n = len(T) * len(e["seeds"]); c = e["compare"]; diff = [S[c["system"]][k] - S[c["baseline"]][k] for k in e["seeds"]]; m = sum(diff) / len(diff)
    g = random.Random(42); N = len(diff); bs = sorted(sum(g.choices(diff, k=N)) / N for _ in range(10000)); lo, hi = bs[249], bs[9749]
    if N <= 16: p = sum(sum(x if b >> i & 1 else -x for i, x in enumerate(diff)) / N >= m - 1e-9 for b in range(1 << N)) / (1 << N)
    else: p = (1 + sum(sum(x if g.random() < .5 else -x for x in diff) / N >= m - 1e-9 for _ in range(20000))) / 20001
    ws, wb = W[c["system"]] / n, W[c["baseline"]] / n
    return {"plan": plan, "frozen_utc": z["time_utc"], "log_end": head, "answers": len(rows), "tasks": len(T), "seeds": N,
            "systems": {s: {"solved": round(sum(S[s].values()) / N, 2), "work_per_task": round(W[s] / n, 2), "errors": E[s], "seconds_per_task": round(sec[s] / n, 3)} for s in S},
            "difference": round(m, 2), "interval": [round(lo, 2), round(hi, 2)], "p_one_sided": round(p, 5), "up": sum(x > 0 for x in diff), "down": sum(x < 0 for x in diff),
            "verdict": "SUPPORTED" if p < .05 and lo > 0 and m >= c["pass_mark_points"] else "NOT SUPPORTED", "more_work": ws > 1.05 * wb}

def report(path, quiet=False):
    e, d, o = load(path); r = score(e, d, path, o); c = e["compare"]
    L = [f"# {e['name']}", "", f"**Question:** {e['question']}", "", f"**{r['verdict']}:** {c['system']} against {c['baseline']}: {r['difference']:+.1f} points [{r['interval'][0]:+.1f}, {r['interval'][1]:+.1f}], pass mark {c['pass_mark_points']}, p = {r['p_one_sided']:.3g}, {r['up']} seeds up and {r['down']} down.", ""]
    if r["more_work"]: L += [f"**Careful:** {c['system']} used over 5% more work than {c['baseline']}. The gain may come from that.", ""]
    L += ["| System | Solved | Work per task | Errors | Generation | Parent |", "|---|---:|---:|---:|---:|---|"]
    for s, v in sorted(r["systems"].items(), key=lambda z: -z[1]["solved"]):
        q = e["systems"][s]; L.append(f"| {s} | {v['solved']:.1f}% | {v['work_per_task']:,.1f} | {v['errors']} | {q.get('generation', 0)} | {q.get('parent', '-')} |")
    L += ["", f"{r['tasks']} tasks, {r['seeds']} seeds, {r['answers']} answers. Limit: {e['budget']} units of work a task.", "", f"Plan frozen {r['frozen_utc']} by this computer's clock: `{r['plan']}`. End of the answer log: `{r['log_end']}`.", "",
          "**What this does not show:** work is what each system reported. The proof shows that files fit together, not that they were made honestly: whoever holds all the files can rebuild them, unless the plan hash was published first."]
    md = "\n".join(L) + "\n"; body = "".join(f"<h1>{html.escape(l[2:])}</h1>" if l.startswith("# ") else "" if l.startswith("|--") else "<p>" + html.escape(l.replace("**", "").replace("`", "")) + "</p>" if not l.startswith("|") and l else "" for l in L)
    cells = [[html.escape(x.strip()) for x in l.strip("|").split("|")] for l in L if l.startswith("|") and not l.startswith("|--")]
    table = "<table>" + "".join("<tr>" + "".join(f"<{t}>{x}</{t}>" for x in row) + "</tr>" for i, row in enumerate(cells) for t in ("th" if i == 0 else "td",)) + "</table>"
    page = f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>{html.escape(e['name'])}</title><style>body{{font:16px/1.5 system-ui;max-width:50rem;margin:2rem auto;padding:0 1rem}}table{{border-collapse:collapse}}td,th{{border:1px solid #999;padding:.3rem .6rem;text-align:left}}p{{overflow-wrap:anywhere}}</style>{body}{table}</html>\n"
    files = {"report.md": md, "report.html": page, "proof.json": canon(r) + "\n"}
    if quiet: return files
    for n, t in files.items():
        with open(os.path.join(o, n), "w", encoding="utf-8") as f: f.write(t)
    print(md)

def verify(path, rerun=0):
    e, d, o = load(path); new = report(path, quiet=True)
    for n, t in new.items():
        with open(os.path.join(o, n), encoding="utf-8") as f:
            if f.read() != t: raise Stop(f"{n} does not match the answers")
    print("plan unchanged, answer log unbroken, every score and the verdict recomputed: match")
    if rerun:
        T = {t["id"]: t for t in tasks(e, d)}; rows, _ = read_log(o); pick = random.Random().sample(rows, min(rerun, len(rows)))
        with room(e, d) as w: bad = [r for r in pick if any(ask(e, w, r["system"], T[r["task"]], r["seed"])[k] != r[k] for k in ("answer", "work", "error"))]
        if bad: raise Stop(f"{len(bad)} of {len(pick)} answers came out differently when run again")
        print(f"{len(pick)} answers run again: identical")
    print("PASS")

def lineage(top):
    out = []
    for r, _, f in os.walk(top):
        if os.path.basename(r) == "out" and "proof.json" in f:
            p = next((os.path.join(os.path.dirname(r), x) for x in sorted(os.listdir(os.path.dirname(r))) if x.endswith(".json") and "systems" in json.load(open(os.path.join(os.path.dirname(r), x)))), None)
            if p: e, q = json.load(open(p)), json.load(open(os.path.join(r, "proof.json"))); out += [(s.get("generation", 0), n, s.get("parent", "-"), q["systems"][n]["solved"], q["systems"][n]["work_per_task"], e["name"]) for n, s in e["systems"].items()]
    print(f"{'Gen':>3}  {'System':20} {'Parent':20} {'Solved':>7} {'Work':>9}  Experiment")
    for g, n, pa, s, w, x in sorted(out): print(f"{g:>3}  {n:20} {pa:20} {s:6.1f}% {w:9,.1f}  {x}")

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("action", choices=["freeze", "run", "report", "verify", "lineage"]); a.add_argument("path"); a.add_argument("--rerun", type=int, default=0); x = a.parse_args()
    try: verify(x.path, x.rerun) if x.action == "verify" else {"freeze": freeze, "run": run, "report": report, "lineage": lineage}[x.action](x.path)
    except (Stop, FileNotFoundError, json.JSONDecodeError) as err: print("STOPPED:", err); sys.exit(1)
