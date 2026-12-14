"""Tests for make_dataset.py.

    python -m unittest test_dataset

make_dataset.py runs as a copy in an empty temp folder, next to made-up chat logs and agent
eval results, so the real logs/, results/ and data/ are never touched. No model needed.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools import TOOL_SPECS

HERE = Path(__file__).parent
MODELFILE = 'FROM some-model\nSYSTEM """\nBe kind.\n"""\nPARAMETER temperature 0.2\n'
SYSTEM = {"role": "system", "content": "Be kind."}


class TestMakeDataset(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="arke_dataset_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for name in ("make_dataset.py", "tools.py"):
            shutil.copy(HERE / name, self.tmp / name)
        (self.tmp / "Modelfile").write_text(MODELFILE, encoding="utf-8")
        # One practice task. make_dataset.py only needs its id.
        practice = self.tmp / "evals" / "agent_train_tasks" / "word_wrap"
        practice.mkdir(parents=True)
        (practice / "task.json").write_text('{"id": "word_wrap"}', encoding="utf-8")

    def write_log(self, items, name="conversations-2026-12.jsonl"):
        (self.tmp / "logs").mkdir(exist_ok=True)
        text = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items)
        (self.tmp / "logs" / name).write_text(text, encoding="utf-8", newline="\n")

    def write_agent_run(self, name, records):
        (self.tmp / "results").mkdir(exist_ok=True)
        (self.tmp / "results" / name).write_text(json.dumps(records), encoding="utf-8")

    def build(self):
        proc = subprocess.run([sys.executable, "make_dataset.py"], cwd=self.tmp,
                              capture_output=True, text=True, encoding="utf-8", timeout=120,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8",
                                       PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with (self.tmp / "data" / "sft.jsonl").open(encoding="utf-8") as f:
            return [json.loads(line) for line in f], proc.stdout

    def test_agent_runs_and_rated_chats_become_examples(self):
        solved = {"id": "word_wrap", "solved": True, "messages": [
            {"role": "user", "content": "Fix the bug."},
            {"role": "assistant", "content": "",
             "tool_calls": [{"function": {"name": "read_file",
                                          "arguments": {"path": "wrap.py"}}}]},
            {"role": "tool", "tool_name": "read_file", "content": "def wrap(text): ..."},
            {"role": "assistant", "content": "Fixed it.<|im_end|>"}]}
        unsolved = dict(solved, solved=False)
        # A scored task (evals/agent_tasks): solved, but it must never be trained on.
        scored = {"id": "median", "solved": True, "messages": [
            {"role": "user", "content": "Fix the bug."},
            {"role": "assistant", "content": "The median is fixed."}]}
        self.write_agent_run("agent_train_arke-code_20261014-1500.json", [solved, unsolved])
        self.write_agent_run("agent_train_arke-code_20261015-0900.json", [solved])  # again
        self.write_agent_run("agent_arke-code_20261016-0900.json", [scored, scored])

        def chat(log_id, *turns):
            messages = []
            for question, answer in turns:
                messages += [{"role": "user", "content": question},
                             {"role": "assistant", "content": answer}]
            return {"id": log_id, "messages": messages}

        self.write_log([
            chat("c1", ("What is a list?", "An unrated answer."), ("And a tuple?", "A fixed list.")),
            {"rate": "c1", "rating": "good", "note": ""},
            chat("c2", ("Hi", "A bad answer.")),
            {"rate": "c2", "rating": "bad", "note": ""},
            chat("c3", ("Hi", "First liked, then not.")),
            {"rate": "c3", "rating": "good", "note": ""},
            {"rate": "c3", "rating": "bad", "note": ""},
            chat("c4", ("Hi", "Never rated.")),
        ])

        rows, printed = self.build()
        self.assertEqual(rows, [
            {"messages": [
                SYSTEM,
                {"role": "user", "content": "Fix the bug."},
                {"role": "assistant", "content": "",
                 "tool_calls": [{"type": "function",
                                 "function": {"name": "read_file",
                                              "arguments": {"path": "wrap.py"}}}]},
                {"role": "tool", "name": "read_file", "content": "def wrap(text): ..."},
                {"role": "assistant", "content": "Fixed it."}],
             "tools": TOOL_SPECS, "source": "agent:word_wrap"},
            # Only the rated turn of the chat: the first answer was never rated.
            {"messages": [
                SYSTEM,
                {"role": "user", "content": "And a tuple?"},
                {"role": "assistant", "content": "A fixed list."}],
             "tools": TOOL_SPECS, "source": "chat:c1"},
        ])
        self.assertIn("2 solved trajectories of practice tasks, 2 of scored tasks left out",
                      printed)
        self.assertIn("4 logged exchanges, 1 marked /good, 2 marked /bad", printed)
        self.assertIn("2 examples (1 agent, 1 chat), 1 tool calls, 0 skipped", printed)

    def test_a_line_separator_inside_a_logged_answer(self):
        # str.splitlines() splits at these three characters, and json.dumps with
        # ensure_ascii=False (how assistant.py writes its log) leaves them as they are.
        answer = "one two three\x85four"
        self.write_log([
            {"id": "c1", "messages": [{"role": "user", "content": "Count."},
                                      {"role": "assistant", "content": answer}]},
            {"rate": "c1", "rating": "good", "note": ""},
        ])
        rows, printed = self.build()
        self.assertEqual([r["messages"] for r in rows],
                         [[SYSTEM, {"role": "user", "content": "Count."},
                           {"role": "assistant", "content": answer}]])
        self.assertIn("1 logged exchanges, 1 marked /good, 0 marked /bad", printed)

    def test_nothing_collected_yet(self):
        rows, printed = self.build()
        self.assertEqual(rows, [])
        self.assertIn("0 examples", printed)


if __name__ == "__main__":
    unittest.main()
