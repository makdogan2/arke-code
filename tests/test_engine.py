"""Agent loop tests with a fake Ollama: no model or network needed.

Run with: .venv\\Scripts\\python.exe -m unittest discover tests
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import engine  # noqa: E402
from engine import Agent, OllamaError  # noqa: E402
from tools import Workspace  # noqa: E402


class FakeResponse:
    """Stands in for a streamed requests response from /api/chat."""

    def __init__(self, lines, status_code=200, body=None):
        self.lines = [json.dumps(line).encode() for line in lines]
        self.status_code = status_code
        self.body = body or {}
        self.text = json.dumps(self.body)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def iter_lines(self):
        return iter(self.lines)

    def json(self):
        return self.body


def text_reply(*chunks):
    return FakeResponse([{"message": {"content": c}} for c in chunks])


def tool_reply(name, arguments):
    return FakeResponse([{"message": {"content": "", "tool_calls": [
        {"function": {"name": name, "arguments": arguments}}]}}])


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "app.py").write_text("x = 1\n", encoding="utf-8")
        self.asked = []

    def tearDown(self):
        self.tmp.cleanup()

    def agent(self, allow=True, logging_on=False):
        def confirm(summary, preview):
            self.asked.append(summary)
            return allow
        return Agent(Workspace(self.root, confirm=confirm), logging_on=logging_on,
                     log_dir=self.root / "logs")

    def run_agent(self, agent, replies, question="hi"):
        with mock.patch.object(engine.requests, "post", side_effect=replies) as post:
            events = list(agent.ask(question, 512, 0.5))
        return events, post

    def test_plain_answer_streams_text_then_done(self):
        agent = self.agent()
        events, post = self.run_agent(agent, [text_reply("Hel", "lo")])
        self.assertEqual(events, [{"type": "text", "chunk": "Hel"}, {"type": "text", "chunk": "lo"},
                                  {"type": "done"}])
        self.assertEqual(agent.history[-1], {"role": "assistant", "content": "Hello"})
        options = post.call_args.kwargs["json"]["options"]
        self.assertEqual(options["num_ctx"], engine.NUM_CTX)

    def test_tool_result_goes_back_to_the_model(self):
        agent = self.agent()
        events, post = self.run_agent(agent, [tool_reply("list_dir", {"path": "."}), text_reply("done")])
        self.assertEqual(events[0], {"type": "tool", "name": "list_dir", "args": {"path": "."}})
        tool_msg = agent.history[2]
        self.assertEqual(tool_msg["role"], "tool")
        self.assertIn("app.py", tool_msg["content"])
        second_call = post.call_args_list[1].kwargs["json"]["messages"]
        self.assertEqual(second_call[-1]["role"], "tool")

    def test_declined_edit_leaves_the_file_alone(self):
        agent = self.agent(allow=False)
        edit = {"path": "app.py", "old_text": "x = 1", "new_text": "x = 2"}
        self.run_agent(agent, [tool_reply("edit_file", edit), text_reply("ok")])
        self.assertEqual(len(self.asked), 1)
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), "x = 1\n")

    def test_allowed_edit_changes_the_file(self):
        agent = self.agent(allow=True)
        edit = {"path": "app.py", "old_text": "x = 1", "new_text": "x = 2"}
        self.run_agent(agent, [tool_reply("edit_file", edit), text_reply("ok")])
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), "x = 2\n")

    def test_ollama_error_drops_the_unanswered_question(self):
        agent = self.agent()
        self.run_agent(agent, [text_reply("first")], question="one")
        error = FakeResponse([], status_code=500, body={"error": "model requires more system memory"})
        with self.assertRaisesRegex(OllamaError, "more system memory"):
            self.run_agent(agent, [tool_reply("list_dir", {}), error], question="two")
        self.assertEqual([m["content"] for m in agent.history], ["one", "first"])

    def test_broken_tool_arguments_do_not_crash(self):
        agent = self.agent()
        events, _ = self.run_agent(agent, [tool_reply("list_dir", "{not json"), text_reply("ok")])
        self.assertEqual(events[0]["args"], {})
        self.assertEqual(events[-1], {"type": "done"})

    def test_too_many_tool_rounds_stops(self):
        agent = self.agent()
        replies = [tool_reply("list_dir", {}) for _ in range(engine.MAX_TOOL_ROUNDS)]
        events, _ = self.run_agent(agent, replies)
        self.assertEqual(events[-1], {"type": "stopped"})

    def test_rating_is_logged(self):
        agent = self.agent(logging_on=True)
        self.assertEqual(agent.rate("good"), "Nothing to rate yet.")
        self.run_agent(agent, [text_reply("answer")])
        self.assertEqual(agent.rate("good", "clear"), "Marked the last answer as good.")
        records = [json.loads(line) for line in agent.log_path().read_text(encoding="utf-8").splitlines()]
        self.assertEqual(records[0]["messages"][-1]["content"], "answer")
        self.assertEqual(records[1], {"rate": records[0]["id"], "rating": "good", "note": "clear",
                                      "time": records[1]["time"]})


if __name__ == "__main__":
    unittest.main()
