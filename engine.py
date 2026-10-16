"""The agent loop behind every front end (terminal now, VS Code next).

Agent.ask() never prints or reads input: it yields events and the front end decides how to
show them. Confirmations for edits and runs go through the Workspace's confirm function, so
each front end passes its own (a terminal prompt, a VS Code dialog).

Events:
    {"type": "text", "chunk": str}             part of the model's answer
    {"type": "tool", "name": str, "args": dict} the model called a tool (about to run)
    {"type": "done"}                            the answer is complete
    {"type": "stopped"}                         too many tool calls in a row
"""

import json
from datetime import datetime
from pathlib import Path

import requests

from context import with_project_context
from tools import TOOL_SPECS

OLLAMA_URL = "http://localhost:11434"
MODEL_NAME = "arke-code"  # change here if the model is renamed
NUM_CTX = 16384
MAX_TOOL_ROUNDS = 8
HISTORY_LIMIT = 30

# Every exchange is appended to logs/ so good ones can become training data (Phase 5).
# Mark the last answer with rate("good") or rate("bad"); make_dataset.py keeps only good ones.
LOG_DIR = Path(__file__).parent / "logs"


class OllamaError(Exception):
    pass


class Agent:
    """One conversation. The defaults are what the terminal and VS Code use; agent_eval.py
    passes its own model, seed and timeout so it scores this exact loop."""

    def __init__(self, workspace, logging_on=True, log_dir=LOG_DIR, model=MODEL_NAME,
                 num_ctx=NUM_CTX, seed=None, timeout=None):
        self.workspace = workspace
        self.logging_on = logging_on
        self.log_dir = Path(log_dir)
        self.model = model
        self.num_ctx = num_ctx
        self.seed = seed
        self.timeout = timeout  # seconds to wait for Ollama between streamed lines
        self.history = []
        self.last_log_id = None

    # ------------------------------------------------------------ conversation

    def trimmed_history(self, limit=HISTORY_LIMIT):
        """Last messages, never starting in the middle of a tool exchange."""
        msgs = self.history[-limit:]
        while msgs and msgs[0]["role"] != "user":
            msgs = msgs[1:]
        return msgs

    def model_messages(self):
        """What the model sees: the trimmed history with the project note in front."""
        return with_project_context(self.trimmed_history(), self.workspace.root)

    def full_messages(self):
        """The whole conversation with the project note, for eval records."""
        return with_project_context(self.history, self.workspace.root)

    def clear(self):
        self.history.clear()

    def ask(self, user_message, max_tokens, temperature):
        """Answer one user message, running tools as the model asks. Yields events."""
        self.history.append({"role": "user", "content": user_message})
        try:
            for _ in range(MAX_TOOL_ROUNDS):
                text, tool_calls = "", []
                for chunk, calls in self._stream(max_tokens, temperature):
                    if chunk:
                        text += chunk
                        yield {"type": "text", "chunk": chunk}
                    tool_calls.extend(calls)
                message = {"role": "assistant", "content": text}
                if tool_calls:
                    message["tool_calls"] = tool_calls
                self.history.append(message)
                if not tool_calls:
                    self.log_exchange(temperature)
                    yield {"type": "done"}
                    return
                for call in tool_calls:
                    name = call["function"]["name"]
                    args = parse_args(call["function"].get("arguments"))
                    yield {"type": "tool", "name": name, "args": args}
                    result = self.workspace.call(name, args)
                    self.history.append({"role": "tool", "tool_name": name, "content": result})
        except (OllamaError, requests.exceptions.RequestException):
            self._drop_unanswered()
            raise
        self.log_exchange(temperature)
        yield {"type": "stopped"}

    def _drop_unanswered(self):
        """Remove the failed turn so the history stays valid for the next question."""
        while self.history and self.history[-1]["role"] != "user":
            self.history.pop()
        if self.history:
            self.history.pop()

    def _stream(self, max_tokens, temperature):
        """One model call. Yields (text_chunk, tool_calls) as Ollama streams them."""
        options = {"temperature": temperature, "num_predict": max_tokens, "num_ctx": self.num_ctx}
        if self.seed is not None:
            options["seed"] = self.seed
        payload = {
            "model": self.model,
            "messages": self.model_messages(),
            "tools": TOOL_SPECS,
            "stream": True,
            "options": options,
        }
        with requests.post(f"{OLLAMA_URL}/api/chat", json=payload, stream=True, timeout=self.timeout) as r:
            if r.status_code != 200:
                # Ollama explains what went wrong in the body, e.g. "model requires more system memory"
                try:
                    detail = r.json().get("error", r.text)
                except ValueError:
                    detail = r.text
                raise OllamaError(f"Ollama returned {r.status_code}: {detail}")
            for line in r.iter_lines():
                if not line:
                    continue
                msg = json.loads(line).get("message", {})
                yield msg.get("content", ""), msg.get("tool_calls") or []

    # ----------------------------------------------------------------- logging

    def log_path(self):
        return self.log_dir / f"conversations-{datetime.now():%Y-%m}.jsonl"

    def write_log(self, record):
        if not self.logging_on:
            return
        self.log_dir.mkdir(exist_ok=True)
        with self.log_path().open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def log_exchange(self, temperature):
        """Save the conversation as the model saw it, ending with this turn's answer."""
        self.last_log_id = f"{datetime.now():%Y%m%d-%H%M%S}-{len(self.history)}"
        self.write_log({"id": self.last_log_id, "time": datetime.now().isoformat(timespec="seconds"),
                        "model": self.model, "temperature": temperature,
                        "project": str(self.workspace.root), "messages": self.model_messages()})

    def rate(self, rating, note=""):
        """Mark the last answer good or bad. Returns a message for the user."""
        if not self.logging_on:
            return "Logging is off (--no-log), so there is nothing to rate."
        if not self.last_log_id:
            return "Nothing to rate yet."
        self.write_log({"rate": self.last_log_id, "rating": rating, "note": note,
                        "time": datetime.now().isoformat(timespec="seconds")})
        return f"Marked the last answer as {rating}."


def parse_args(args):
    """Tool arguments arrive as a dict or a JSON string; a broken string becomes {}."""
    if isinstance(args, str):
        try:
            return json.loads(args or "{}")
        except json.JSONDecodeError:
            return {}
    return args or {}
