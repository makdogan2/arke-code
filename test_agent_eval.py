"""Tests for the two task sets of agent_eval.py: scored tasks and practice tasks.

    python -m unittest test_agent_eval

No model and no Ollama. agent_eval.py and make_dataset.py run as copies in an empty temp
folder with two tiny tasks made here, one scored and one for practice. A stand-in for the
requests package plays Ollama: it answers every task with the one edit that fixes it, so a
run goes through the real tool loop, the real scoring and the real files.
"""

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent

FAKE_REQUESTS = '''
"""Stand-in for requests: an Ollama that fixes calc.py with one edit, then answers."""


import json as jsonlib


class Response:
    status_code = 200

    def __init__(self, data):
        self._data = data

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        pass

    def json(self):
        return self._data

    def iter_lines(self):
        return iter([jsonlib.dumps(self._data)])


class exceptions:
    RequestException = Exception


def get(url, timeout=None):
    return Response({"models": []})


def post(url, timeout=None, json=None, stream=False):
    if any(m["role"] == "tool" for m in json["messages"]):
        return Response({"message": {"content": "Changed the minus into a plus."}})
    edit = {"path": "calc.py", "old_text": "return a - b", "new_text": "return a + b"}
    return Response({"message": {"content": "", "tool_calls": [
        {"function": {"name": "edit_file", "arguments": edit}}]}})
'''

CALC = '"""A calculator with one bug."""\n\n\ndef add(a, b):\n    return a - b\n'
VISIBLE = ("import unittest\n\nfrom calc import add\n\n\nclass TestCalc(unittest.TestCase):\n"
           "    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n")
HIDDEN = ("import unittest\nfrom calc import add\n\n\nclass Hidden(unittest.TestCase):\n"
          "    def test_add(self):\n        self.assertEqual(add(10, 1), 11)\n")


class TestTaskSets(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="arke_agent_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for name in ("agent_eval.py", "context.py", "engine.py", "make_dataset.py", "tools.py"):
            shutil.copy(HERE / name, self.tmp / name)
        (self.tmp / "requests.py").write_text(FAKE_REQUESTS, encoding="utf-8")
        (self.tmp / "Modelfile").write_text('FROM x\nSYSTEM """\nBe kind.\n"""\n',
                                            encoding="utf-8")
        self.make_task("agent_tasks", "t_score")
        self.make_task("agent_train_tasks", "t_practice")

    def make_task(self, folder, task_id, hidden=HIDDEN, name=None):
        task = self.tmp / "evals" / folder / (name or task_id)
        (task / "project").mkdir(parents=True)
        (task / "project" / "calc.py").write_text(CALC, encoding="utf-8", newline="\n")
        (task / "project" / "test_calc.py").write_text(VISIBLE, encoding="utf-8", newline="\n")
        (task / "hidden_test.py").write_text(hidden, encoding="utf-8", newline="\n")
        (task / "task.json").write_text(json.dumps({
            "id": task_id, "description": "add() subtracts.",
            "fix": [{"file": "calc.py", "old": "    return a - b\n",
                     "new": "    return a + b\n"}]}), encoding="utf-8")

    def run_script(self, *args):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, *args], cwd=self.tmp, capture_output=True,
                              text=True, encoding="utf-8", env=env, timeout=300)

    def results(self, pattern):
        return sorted(p.name for p in (self.tmp / "results").glob(pattern))

    # ------------------------------------------------------------- --check

    def test_check_covers_both_sets(self):
        proc = self.run_script("agent_eval.py", "--check")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        lines = [line.split() for line in proc.stdout.splitlines() if line.startswith("  ")]
        self.assertEqual(lines, [["ok", "eval", "t_score"], ["ok", "train", "t_practice"]])
        self.assertIn("2/2 tasks are sound (1 scored, 1 for training).", proc.stdout)

    def test_check_without_a_practice_folder(self):
        shutil.rmtree(self.tmp / "evals" / "agent_train_tasks")
        proc = self.run_script("agent_eval.py", "--check")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("1/1 tasks are sound (1 scored, 0 for training).", proc.stdout)

    def test_check_refuses_a_practice_task_with_the_id_of_a_scored_one(self):
        self.make_task("agent_train_tasks", "t_score", name="copy_of_the_scored_task")
        proc = self.run_script("agent_eval.py", "--check")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("same id as a scored task", proc.stdout)
        self.assertIn("2/3 tasks are sound", proc.stdout)

    def test_check_refuses_a_practice_task_its_own_fix_does_not_solve(self):
        wrong = HIDDEN.replace("add(10, 1), 11", "add(10, 1), 12")
        self.make_task("agent_train_tasks", "t_unsound", hidden=wrong)
        proc = self.run_script("agent_eval.py", "--check")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("FAIL train t_unsound", proc.stdout)
        self.assertIn("hidden tests fail", proc.stdout)

    # ---------------------------------------------------------------- runs

    def test_a_scored_run_goes_into_the_score_file(self):
        proc = self.run_script("agent_eval.py")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("arke-code: 1/1 bugs fixed", proc.stdout)
        self.assertEqual(self.results("agent_train_*.json"), [])
        (name,) = self.results("agent_*.json")
        records = json.loads((self.tmp / "results" / name).read_text(encoding="utf-8"))
        self.assertEqual([(r["id"], r["solved"], r["tools"]) for r in records],
                         [("t_score", True, ["edit_file"])])
        with (self.tmp / "results" / "agent_scores.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([(r["model"], r["solved"], r["total"]) for r in rows],
                         [("arke-code", "1", "1")])

    def test_a_practice_run_stays_out_of_the_score_file(self):
        proc = self.run_script("agent_eval.py", "--train", "--tag", "r0")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("Practice tasks: arke-code on 1 tasks", proc.stdout)
        self.assertIn("not a score", proc.stdout)
        (name,) = self.results("agent_*.json")
        self.assertTrue(name.startswith("agent_train_arke-code_r0_"), name)
        records = json.loads((self.tmp / "results" / name).read_text(encoding="utf-8"))
        self.assertEqual([(r["id"], r["solved"]) for r in records], [("t_practice", True)])
        self.assertFalse((self.tmp / "results" / "agent_scores.csv").exists())

    def test_only_picks_from_the_set_that_is_run(self):
        proc = self.run_script("agent_eval.py", "--train", "--only", "t_score")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("on 0 tasks", proc.stdout)

    def test_only_practice_runs_reach_the_dataset(self):
        self.assertEqual(self.run_script("agent_eval.py").returncode, 0)
        proc = self.run_script("make_dataset.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("0 solved trajectories of practice tasks, 1 of scored tasks left out",
                      proc.stdout)
        self.assertEqual((self.tmp / "data" / "sft.jsonl").read_text(encoding="utf-8"), "")

        self.assertEqual(self.run_script("agent_eval.py", "--train").returncode, 0)
        proc = self.run_script("make_dataset.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("1 solved trajectories of practice tasks, 1 of scored tasks left out",
                      proc.stdout)
        with (self.tmp / "data" / "sft.jsonl").open(encoding="utf-8") as f:
            rows = [json.loads(line) for line in f]
        self.assertEqual([r["source"] for r in rows], ["agent:t_practice"])
        roles = [m["role"] for m in rows[0]["messages"]]
        self.assertEqual(roles, ["system", "user", "assistant", "tool", "assistant"])
        self.assertEqual(rows[0]["messages"][2]["tool_calls"][0]["function"],
                         {"name": "edit_file",
                          "arguments": {"path": "calc.py", "old_text": "return a - b",
                                        "new_text": "return a + b"}})
        self.assertEqual(rows[0]["messages"][-1]["content"], "Changed the minus into a plus.")


if __name__ == "__main__":
    unittest.main()
