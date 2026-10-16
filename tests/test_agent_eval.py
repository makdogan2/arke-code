"""agent_eval.run_agent drives the real engine loop; checked here with a fake Ollama."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import agent_eval  # noqa: E402
import engine  # noqa: E402
from test_engine import FakeResponse, text_reply, tool_reply  # noqa: E402


class RunAgentTests(unittest.TestCase):
    def run_agent(self, replies):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(engine.requests, "post", side_effect=replies) as post:
            log = agent_eval.run_agent("some-model", tmp, 8192)
        return log, post

    def test_uses_eval_settings_and_records_calls(self):
        log, post = self.run_agent([tool_reply("list_dir", {}), text_reply("fixed it")])
        sent = post.call_args.kwargs
        self.assertEqual(sent["json"]["model"], "some-model")
        self.assertEqual(sent["json"]["options"],
                         {"temperature": 0, "num_predict": 4096, "num_ctx": 8192, "seed": 42})
        self.assertEqual(sent["timeout"], agent_eval.TASK_TIMEOUT)
        self.assertEqual(log["stopped"], "answered")
        self.assertEqual(log["calls"], ["list_dir"])
        self.assertTrue(log["messages"][0]["content"].endswith(agent_eval.INSTRUCTION))
        self.assertEqual(log["messages"][-1], {"role": "assistant", "content": "fixed it"})

    def test_ollama_error_is_recorded_not_raised(self):
        log, _ = self.run_agent([FakeResponse([], status_code=500, body={"error": "out of memory"})])
        self.assertTrue(log["stopped"].startswith("error:"))
        self.assertIn("out of memory", log["stopped"])

    def test_round_limit_matches_the_assistant(self):
        log, _ = self.run_agent([tool_reply("list_dir", {}) for _ in range(engine.MAX_TOOL_ROUNDS)])
        self.assertEqual(log["stopped"], "too many rounds")
        self.assertEqual(len(log["calls"]), engine.MAX_TOOL_ROUNDS)


class ScoreTests(unittest.TestCase):
    def fixed_copy(self, tmp):
        task = agent_eval.load_tasks(["bank_account"])[0]
        agent_eval.copy_project(task, tmp)
        hashes = agent_eval.test_hashes(tmp)
        for f in task["fix"]:
            p = Path(tmp) / f["file"]
            p.write_text(p.read_text(encoding="utf-8").replace(f["old"], f["new"]), encoding="utf-8")
        return task, hashes

    def test_new_files_are_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            task, hashes = self.fixed_copy(tmp)
            Path(tmp, "test_repro.py").write_text("print('repro')\n", encoding="utf-8")
            self.assertEqual(agent_eval.score(task, tmp, hashes), (True, ""))

    def test_edited_test_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            task, hashes = self.fixed_copy(tmp)
            Path(tmp, "test_bank.py").write_text("", encoding="utf-8")
            self.assertEqual(agent_eval.score(task, tmp, hashes), (False, "edited the test files"))


if __name__ == "__main__":
    unittest.main()
