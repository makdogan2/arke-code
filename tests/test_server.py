"""arke_server.py protocol tests, in memory with a fake Ollama and once as a real process."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import engine  # noqa: E402
from arke_server import Server  # noqa: E402
from engine import Agent  # noqa: E402
from test_engine import FakeResponse, text_reply, tool_reply  # noqa: E402
from tools import Workspace  # noqa: E402


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "app.py").write_text("x = 1\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def serve(self, messages, replies=()):
        """Feed the messages to a server, return everything it sent."""
        inp = io.StringIO("".join(json.dumps(m) + "\n" for m in messages))
        out = io.StringIO()
        server = Server(Agent(Workspace(self.root), logging_on=False), inp, out)
        with mock.patch.object(engine.requests, "post", side_effect=list(replies)):
            server.serve()
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def test_ready_then_answer(self):
        sent = self.serve([{"type": "ask", "text": "hi"}], [text_reply("Hel", "lo")])
        self.assertEqual(sent[0]["type"], "ready")
        self.assertEqual(sent[0]["root"], str(self.root.resolve()))
        self.assertEqual(sent[1:], [{"type": "text", "chunk": "Hel"}, {"type": "text", "chunk": "lo"},
                                    {"type": "done"}])

    def test_edit_waits_for_confirmation(self):
        edit = {"path": "app.py", "old_text": "x = 1", "new_text": "x = 2"}
        sent = self.serve([{"type": "ask", "text": "change x"}, {"type": "confirm_reply", "id": 1, "ok": True}],
                          [tool_reply("edit_file", edit), text_reply("changed")])
        confirm = next(m for m in sent if m["type"] == "confirm")
        self.assertEqual(confirm["id"], 1)
        self.assertIn("app.py", confirm["summary"])
        self.assertIn("x = 2", confirm["preview"])
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), "x = 2\n")
        self.assertEqual(sent[-1], {"type": "done"})

    def test_declined_edit_leaves_the_file_alone(self):
        edit = {"path": "app.py", "old_text": "x = 1", "new_text": "x = 2"}
        self.serve([{"type": "ask", "text": "change x"}, {"type": "confirm_reply", "id": 1, "ok": False}],
                   [tool_reply("edit_file", edit), text_reply("ok")])
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), "x = 1\n")

    def test_closed_editor_counts_as_no(self):
        edit = {"path": "app.py", "old_text": "x = 1", "new_text": "x = 2"}
        self.serve([{"type": "ask", "text": "change x"}], [tool_reply("edit_file", edit), text_reply("ok")])
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), "x = 1\n")

    def test_only_a_literal_true_allows(self):
        edit = {"path": "app.py", "old_text": "x = 1", "new_text": "x = 2"}
        self.serve([{"type": "ask", "text": "change x"}, {"type": "confirm_reply", "id": 1, "ok": "yes"}],
                   [tool_reply("edit_file", edit), text_reply("ok")])
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), "x = 1\n")

    def test_ollama_error_is_reported_and_session_goes_on(self):
        error = FakeResponse([], status_code=500, body={"error": "model not found"})
        sent = self.serve([{"type": "ask", "text": "one"}, {"type": "ask", "text": "two"}],
                          [error, text_reply("fine")])
        self.assertEqual(sent[1]["type"], "error")
        self.assertIn("model not found", sent[1]["message"])
        self.assertEqual(sent[-1], {"type": "done"})

    def test_bad_input_gets_an_error_not_a_crash(self):
        inp = io.StringIO("not json\n" + json.dumps({"type": "nope"}) + "\n")
        out = io.StringIO()
        Server(Agent(Workspace(self.root), logging_on=False), inp, out).serve()
        sent = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([m["type"] for m in sent], ["ready", "error", "error"])


class ProcessTest(unittest.TestCase):
    def test_real_process_speaks_utf8_json_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            lines = "﻿" + json.dumps({"type": "clear"}) + "\n" + \
                    json.dumps({"type": "şöyle bir şey"}, ensure_ascii=False) + "\n"
            proc = subprocess.run([sys.executable, str(ROOT / "arke_server.py"), "--root", tmp, "--no-log"],
                                  input=lines.encode("utf-8"), capture_output=True, timeout=30)
        sent = [json.loads(line) for line in proc.stdout.decode("utf-8").splitlines()]
        self.assertEqual([m["type"] for m in sent], ["ready", "info", "error"], proc.stderr.decode())
        self.assertIn("şöyle bir şey", sent[2]["message"])


if __name__ == "__main__":
    unittest.main()
