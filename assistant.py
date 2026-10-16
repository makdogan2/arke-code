import argparse
import sys
from pathlib import Path

import requests

from engine import MODEL_NAME, OLLAMA_URL, Agent, OllamaError
from tools import Workspace


def check_ollama():
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        models = [m["name"] for m in r.json().get("models", [])]
    except requests.exceptions.RequestException:
        print("Ollama is not running. Open the Ollama app and try again.")
        sys.exit(1)
    if not any(m.split(":")[0] == MODEL_NAME for m in models):
        print(f"Model '{MODEL_NAME}' not found. Available: {models}")
        print(f"Create it with: ollama create {MODEL_NAME} -f Modelfile")
        sys.exit(1)


def short(value, limit=60):
    text = repr(value)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def show_reply(agent, user_message, max_tokens, temperature):
    """Print the agent's events as they arrive."""
    for event in agent.ask(user_message, max_tokens, temperature):
        if event["type"] == "text":
            print(event["chunk"], end="", flush=True)
        elif event["type"] == "tool":
            shown = ", ".join(f"{k}={short(v)}" for k, v in event["args"].items())
            print(f"\n  [tool] {event['name']}({shown})", flush=True)
        elif event["type"] == "done":
            print()
        elif event["type"] == "stopped":
            print("\n  (stopped: too many tool calls in a row)")


def read_pasted_code():
    print("  Paste your code, then press Enter on an empty line:")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    print(f"  ({len(lines)} lines received)")
    return "Review this code:\n```\n" + "\n".join(lines) + "\n```"


def main():
    ap = argparse.ArgumentParser(description="Arke Code, a local coding assistant.")
    ap.add_argument("--root", default=".", help="project folder the assistant may read (default: here)")
    ap.add_argument("--no-log", action="store_true", help="do not save conversations to logs/")
    args = ap.parse_args()
    agent = Agent(Workspace(args.root), logging_on=not args.no_log)
    check_ollama()

    print("=" * 60)
    print("  ARKE CODE - local code assistant")
    print("=" * 60)
    print(f"Project: {agent.workspace.root}")
    print("Tools: list_dir, read_file, grep, search_code, git_diff | ask first: edit_file, write_file, "
          "run_python, run_tests")
    print("Commands: /quit  /clear  /temp 0.5  /long  /short  /paste  /settings  /good  /bad")
    if agent.logging_on:
        print(f"Logging to {agent.log_path().relative_to(Path(__file__).parent)} (--no-log to turn off)")

    max_tokens = 2048
    temp = 0.5

    while True:
        print()
        user_input = input("You > ").strip()
        if not user_input:
            continue

        if user_input == "/quit":
            print("See you!")
            break
        if user_input == "/clear":
            agent.clear()
            print("  History cleared.")
            continue
        if user_input.startswith("/temp "):
            try:
                temp = max(0.1, min(2.0, float(user_input.split()[1])))
                print(f"  Temperature: {temp}")
            except ValueError:
                print("  Usage: /temp 0.5")
            continue
        if user_input == "/long":
            max_tokens = 4096
            print("  Max tokens: 4096")
            continue
        if user_input == "/short":
            max_tokens = 512
            print("  Max tokens: 512")
            continue
        if user_input == "/settings":
            print(f"  Model: {MODEL_NAME} | Temp: {temp} | Max tokens: {max_tokens} "
                  f"| History: {len(agent.history)} messages | Project: {agent.workspace.root}")
            continue
        if user_input.split()[0] in ("/good", "/bad"):
            command = user_input.split()[0]
            print("  " + agent.rate(command[1:], user_input[len(command):].strip()))
            continue
        if user_input == "/paste":
            user_input = read_pasted_code()

        print("\nArke Code > ", end="", flush=True)
        try:
            show_reply(agent, user_input, max_tokens, temp)
        except (OllamaError, requests.exceptions.RequestException) as e:
            # the agent already dropped the unanswered question, so the session can go on
            print(f"\n  [error] {e}")
            print("  Check 'ollama ps' and the Ollama app, then ask again.")


if __name__ == "__main__":
    main()
