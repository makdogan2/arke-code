"""Arke Code for editors: one JSON message per line on stdin and stdout.

The VS Code extension starts this process and talks to it; any editor could.

Editor -> server:
    {"type": "ask", "text": str, "max_tokens": 2048, "temperature": 0.5}
    {"type": "confirm_reply", "id": int, "ok": bool}    answer to a "confirm"
    {"type": "rate", "value": "good" | "bad", "note": str}
    {"type": "clear"}

Server -> editor:
    {"type": "ready", "root": str, "model": str, "logging": bool}
    the engine's events: text, tool, done, stopped (see engine.py)
    {"type": "confirm", "id": int, "summary": str, "preview": str}   edits and runs ask first
    {"type": "info", "message": str}
    {"type": "error", "message": str}

Anything printed with print() goes to stderr, so a stray print can never break the stream.
"""

import argparse
import io
import json
import sys
from itertools import count

import requests

from engine import MODEL_NAME, Agent, OllamaError
from tools import Workspace


class Server:
    def __init__(self, agent, inp, out):
        self.agent = agent
        self.inp = inp
        self.out = out
        self.ids = count(1)
        agent.workspace.confirm = self.confirm

    def send(self, message):
        self.out.write(json.dumps(message, ensure_ascii=False) + "\n")
        self.out.flush()

    def read(self):
        """Next message from the editor, or None when the editor closed the pipe."""
        for line in self.inp:
            line = line.strip().lstrip("﻿")
            if not line:
                continue
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                self.send({"type": "error", "message": f"not JSON: {line[:80]}"})
        return None

    def confirm(self, summary, preview):
        """Ask the editor; wait for its answer. Only an explicit yes allows the change."""
        cid = next(self.ids)
        self.send({"type": "confirm", "id": cid, "summary": summary, "preview": preview})
        while True:
            msg = self.read()
            if msg is None:
                return False
            if msg.get("type") == "confirm_reply" and msg.get("id") == cid:
                return msg.get("ok") is True
            self.send({"type": "error", "message": "waiting for an answer to the confirmation first"})

    def handle(self, msg):
        kind = msg.get("type")
        if kind == "ask":
            text = (msg.get("text") or "").strip()
            if not text:
                self.send({"type": "error", "message": "empty question"})
                return
            try:
                for event in self.agent.ask(text, int(msg.get("max_tokens", 2048)),
                                            float(msg.get("temperature", 0.5))):
                    self.send(event)
            except (OllamaError, requests.exceptions.RequestException) as e:
                self.send({"type": "error", "message": f"{e}. Check 'ollama ps' and the Ollama app."})
        elif kind == "rate":
            self.send({"type": "info", "message": self.agent.rate(msg.get("value", ""), msg.get("note", ""))})
        elif kind == "clear":
            self.agent.clear()
            self.send({"type": "info", "message": "History cleared."})
        else:
            self.send({"type": "error", "message": f"unknown message type: {kind!r}"})

    def serve(self):
        self.send({"type": "ready", "root": str(self.agent.workspace.root), "model": MODEL_NAME,
                   "logging": self.agent.logging_on})
        while True:
            msg = self.read()
            if msg is None:
                return
            self.handle(msg)


def main():
    ap = argparse.ArgumentParser(description="Arke Code server for editors (JSON lines on stdin/stdout).")
    ap.add_argument("--root", default=".", help="project folder the assistant may work in")
    ap.add_argument("--no-log", action="store_true", help="do not save conversations to logs/")
    args = ap.parse_args()

    out = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", newline="\n")
    inp = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8")
    sys.stdout = sys.stderr  # keep stray prints out of the protocol stream
    Server(Agent(Workspace(args.root), logging_on=not args.no_log), inp, out).serve()


if __name__ == "__main__":
    main()
