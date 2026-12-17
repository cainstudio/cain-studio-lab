"""Tries to cheat or break the lab. usage: python3 test_lab.py"""
import json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
GOOD = 'import json,sys\nq=json.loads(sys.stdin.readline())\nprint(json.dumps({"answer":q["input"]*2,"work":1}))\n'
BAD = GOOD.replace('q["input"]*2', '0')
class Lab(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = self.t.name; self.x = self.p("e.json")
        self.w("good.py", GOOD); self.w("bad.py", BAD); self.w("t.jsonl", "".join(json.dumps({"id": i, "input": i, "expected": 2 * i}) + "\n" for i in range(1, 4)))
        self.e = {"name": "n", "question": "q", "tasks": "t.jsonl", "systems": {"good": {"command": [sys.executable, "good.py"]}, "bad": {"command": [sys.executable, "bad.py"]}},
                  "seeds": [1, 2, 3, 4, 5], "budget": 10, "timeout_seconds": 5, "compare": {"system": "good", "baseline": "bad", "pass_mark_points": 5}, "files": ["good.py", "bad.py"]}
        self.save()
    def tearDown(self): self.t.cleanup()
    def p(self, *a): return os.path.join(self.d, *a)
    def w(self, n, s):
        with open(self.p(n), "w") as f: f.write(s)
    def save(self): self.w("e.json", json.dumps(self.e))
    def lab(self, *a, env=None): r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "lab.py"), *a, self.x], capture_output=True, text=True, env={**os.environ, **(env or {})}); return r.returncode, r.stdout
    def full(self, **k):
        self.save()
        for a in ("freeze", "run", "report"): self.assertEqual(self.lab(a, **k)[0], 0)
    def proof(self): return json.load(open(self.p("out", "proof.json")))
    def rows(self): return [json.loads(l) for l in open(self.p("out", "log.jsonl"))]
    def stops(self, word, action="verify"): c, o = self.lab(action); self.assertEqual(c, 1, o); self.assertIn(word, o)
    def test_honest_run(self):
        self.full(); self.assertEqual(self.proof()["verdict"], "SUPPORTED"); c, o = self.lab("verify", "--rerun", "5"); self.assertEqual(c, 0); self.assertIn("identical", o)
    def test_same_system_is_not_supported(self): self.w("good.py", BAD); self.full(); self.assertEqual(self.proof()["verdict"], "NOT SUPPORTED")
    def test_needs_frozen_plan(self): self.stops("freeze the plan", "run")
    def test_moved_pass_mark(self): self.full(); self.e["compare"]["pass_mark_points"] = 1; self.save(); self.stops("changed since")
    def test_changed_system(self): self.full(); self.w("good.py", GOOD + "#\n"); self.stops("changed since")
    def test_changed_tasks(self): self.full(); self.w("t.jsonl", open(self.p("t.jsonl")).read().replace('"expected": 2', '"expected": 0')); self.stops("changed since")
    def edit(self, f): L = open(self.p("out", "log.jsonl")).read().splitlines(); f(L); self.w("out/log.jsonl", "\n".join(L) + "\n")
    def test_edited_answer(self): self.full(); self.edit(lambda L: L.__setitem__(4, L[4].replace('"work":1', '"work":2'))); self.stops("log line 5")
    def test_removed_answer(self): self.full(); self.edit(lambda L: L.pop(3)); self.stops("log line 4")
    def test_cut_off_log(self): self.full(); self.edit(lambda L: L.pop()); self.stops("expected each")
    def test_edited_report(self): self.full(); self.w("out/report.md", open(self.p("out", "report.md")).read().replace("100.0", "99.0")); self.stops("report.md")
    def test_resume(self):
        self.full(); self.edit(lambda L: L.__delitem__(slice(10, None))); self.assertIn("20 new", self.lab("run")[1]); self.lab("report"); self.assertEqual(self.lab("verify")[0], 0)
    def test_over_budget_scores_nothing(self): self.w("good.py", GOOD.replace('"work":1', '"work":11')); self.full(); self.assertEqual(self.proof()["systems"]["good"], {**self.proof()["systems"]["good"], "solved": 0, "errors": 15})
    def test_more_work_is_flagged(self): self.w("good.py", GOOD.replace('"work":1', '"work":5')); self.full(); self.assertIn("Careful", open(self.p("out", "report.md")).read())
    def test_crash_silence_and_hang(self):
        self.e["timeout_seconds"] = .3
        for s in ("raise SystemExit(3)", "", "while 1: pass"):
            self.w("good.py", s); self.save(); subprocess.run(["rm", "-rf", self.p("out")]); self.full(); self.assertEqual(self.proof()["systems"]["good"]["errors"], 15)
    def test_answers_and_keys_are_out_of_reach(self):
        self.w("good.py", 'import json,os\nprint(json.dumps({"answer":[sorted(os.listdir(".")),"MY_SECRET" in os.environ],"work":1}))'); self.full(env={"MY_SECRET": "x"})
        self.assertEqual(next(r for r in self.rows() if r["system"] == "good")["answer"], [["bad.py", "good.py"], False])
    def test_tasks_cannot_be_listed_as_files(self): self.e["files"].append("t.jsonl"); self.save(); self.lab("freeze"); self.stops("show the systems the answers", "run")
    def test_few_seeds(self): self.e["seeds"] = [1, 2]; self.save(); self.stops("5 different seeds", "freeze")
    def test_file_outside(self): self.e["files"].append("../x"); self.save(); self.stops("outside", "freeze")
if __name__ == "__main__": unittest.main()
