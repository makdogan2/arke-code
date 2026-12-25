"""Score Arke Code as an agent: can it fix a real bug on its own?

Each task in evals/agent_tasks/<id>/ is a tiny project with one planted bug and a
failing test. The agent gets a fresh copy and one instruction, and runs through the same loop
as the terminal and VS Code (engine.py: project note, history trimming, round
limit), with every action auto-approved inside the throwaway folder. Afterwards the
task counts as solved only if:

  1. the visible tests pass,
  2. hidden tests it never saw also pass (so the fix is real, not test-shaped),
  3. it did not edit or delete the test files it was given (adding files is fine).

There are two sets of tasks, and they never mix:
  evals/agent_tasks/        the score. Nothing is ever trained on these.
  evals/agent_train_tasks/  practice. make_dataset.py turns solved runs of these into
                            training data; they are not part of any score.

Usage:
    python agent_eval.py --check              # prove every task is broken and fixable
    python agent_eval.py                      # run all tasks on arke-code
    python agent_eval.py --only median slugify --tag prompt-v2
    python agent_eval.py --train              # run the practice tasks to collect training data
"""

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import requests

from engine import Agent, OllamaError
from tools import Workspace

ROOT = Path(__file__).parent
TASKS_DIR = ROOT / "evals" / "agent_tasks"              # the score
TRAIN_TASKS_DIR = ROOT / "evals" / "agent_train_tasks"  # practice, for training data
RESULTS = ROOT / "results"
OLLAMA_URL = "http://localhost:11434"
TASK_TIMEOUT = 600  # seconds of wall clock per task
INSTRUCTION = ("The tests in this project are failing. Find the bug and fix it. "
               "Do not modify the test files. When you are done, say briefly what you changed.")
# A task.json may set its own "instruction" (e.g. a user's bug report when no test fails yet)
# and "visible_tests_pass": true when only the hidden tests catch the bug.


# ---------------------------------------------------------------------- tasks

def load_tasks(only=None, folder=TASKS_DIR):
    tasks = []
    for d in sorted(folder.iterdir()) if folder.is_dir() else []:
        meta = d / "task.json"
        if meta.exists() and (not only or d.name in only):
            tasks.append({**json.loads(meta.read_text(encoding="utf-8")), "dir": d})
    return tasks


def copy_project(task, dest):
    shutil.copytree(task["dir"] / "project", dest, dirs_exist_ok=True)


def test_hashes(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(folder).glob("test*.py"))}


def run_unittest(folder, module=None):
    cmd = [sys.executable, "-B", "-m", "unittest"] + ([module] if module else ["discover", "-s", "."])
    try:
        proc = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return False, "timeout"
    last = (proc.stderr.strip().splitlines() or ["?"])[-1]
    return proc.returncode == 0, last


def score(task, folder, original_hashes):
    # The shipped test files must be untouched; new files (a repro script named test_bug.py,
    # say) are fine, since the hidden tests come from outside the folder anyway.
    now = test_hashes(folder)
    if any(now.get(name) != digest for name, digest in original_hashes.items()):
        return False, "edited the test files"
    ok, last = run_unittest(folder)
    if not ok:
        return False, f"visible tests fail ({last})"
    shutil.copy(task["dir"] / "hidden_test.py", Path(folder) / "hidden_test.py")
    ok, last = run_unittest(folder, "hidden_test")
    if not ok:
        return False, f"hidden tests fail ({last})"
    return True, ""


# ---------------------------------------------------------------------- agent

def run_agent(model, folder, num_ctx, instruction=INSTRUCTION):
    """Run the real agent loop (engine.py) with every action approved. Returns a log dict."""
    ws = Workspace(folder, confirm=lambda summary, preview: True)
    agent = Agent(ws, logging_on=False, model=model, num_ctx=num_ctx, seed=42, timeout=TASK_TIMEOUT)
    calls, started, stopped = [], time.time(), "no answer"
    try:
        for event in agent.ask(instruction, 4096, 0):
            if event["type"] == "tool":
                calls.append(event["name"])
            elif event["type"] == "done":
                stopped = "answered"
            elif event["type"] == "stopped":
                stopped = "too many rounds"
            if time.time() - started > TASK_TIMEOUT:
                stopped = "timeout"
                break
    except (OllamaError, requests.exceptions.RequestException) as e:
        stopped = f"error: {e}"
    return {"stopped": stopped, "calls": calls, "messages": agent.full_messages()}


# ----------------------------------------------------------------------- runs

def check():
    """Every task must be broken as shipped (its visible tests fail, unless the task says they
    pass and only the hidden tests catch the bug; the hidden tests always fail) and must pass
    visible and hidden tests with its reference fix. No task may be both scored and trained on."""
    bad = 0
    eval_tasks = load_tasks()
    tasks = eval_tasks + load_tasks(folder=TRAIN_TASKS_DIR)
    scored = {task["id"] for task in eval_tasks}
    for task in tasks:
        problems = []
        practice = task["dir"].parent == TRAIN_TASKS_DIR
        if practice and task["id"] in scored:
            problems.append("same id as a scored task!")
        with tempfile.TemporaryDirectory() as tmp:
            copy_project(task, tmp)
            visible_ok, _ = run_unittest(tmp)
            if visible_ok != task.get("visible_tests_pass", False):
                problems.append("visible tests pass before the fix!" if visible_ok
                                else "visible tests should pass before the fix")
            hidden = Path(tmp) / "hidden_test.py"
            shutil.copy(task["dir"] / "hidden_test.py", hidden)
            hidden_ok, _ = run_unittest(tmp, "hidden_test")
            hidden.unlink()
            if hidden_ok:
                problems.append("hidden tests pass before the fix!")
            for f in task["fix"]:
                p = Path(tmp) / f["file"]
                text = p.read_text(encoding="utf-8")
                assert text.count(f["old"]) == 1, f"{task['id']}: fix does not apply"
                p.write_text(text.replace(f["old"], f["new"]), encoding="utf-8")
            fixed, why = score(task, tmp, test_hashes(task["dir"] / "project"))
            if not fixed:
                problems.append(why)
        bad += bool(problems)
        print(f"  {'FAIL' if problems else 'ok  '} {'train' if practice else 'eval '} "
              f"{task['id']:<16} {'; '.join(problems)}")
    print(f"\n{len(tasks) - bad}/{len(tasks)} tasks are sound "
          f"({len(eval_tasks)} scored, {len(tasks) - len(eval_tasks)} for training).")
    return bad == 0


def evaluate(model, only, num_ctx, tag, train=False):
    tasks = load_tasks(only, TRAIN_TASKS_DIR if train else TASKS_DIR)
    print(f"{'Practice tasks' if train else 'Agent eval'}: {model} on {len(tasks)} tasks\n")
    records = []
    for n, task in enumerate(tasks, 1):
        t0 = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            copy_project(task, tmp)
            hashes = test_hashes(tmp)
            log = run_agent(model, tmp, num_ctx, task.get("instruction", INSTRUCTION))
            ok, why = score(task, tmp, hashes)
        secs = time.time() - t0
        records.append({"id": task["id"], "solved": ok, "detail": why, "seconds": round(secs, 1),
                        "tool_calls": len(log["calls"]), "tools": log["calls"],
                        "stopped": log["stopped"], "messages": log["messages"]})
        print(f"[{n}/{len(tasks)}] {'PASS' if ok else 'FAIL'} {task['id']:<16} {secs:5.1f}s  "
              f"{len(log['calls']):>2} tool calls  {why}")

    solved = sum(r["solved"] for r in records)
    avg_calls = sum(r["tool_calls"] for r in records) / len(records) if records else 0
    label = f"{model}@{tag}" if tag else model
    print(f"\n{label}: {solved}/{len(records)} bugs fixed, {avg_calls:.1f} tool calls per task")

    RESULTS.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    safe = label.replace(":", "_").replace("/", "_").replace("@", "_")
    name = f"agent_{'train_' if train else ''}{safe}_{stamp}.json"
    (RESULTS / name).write_text(
        json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    if train:
        # Practice runs are training data, not a score: they stay out of agent_scores.csv.
        print(f"Saved results/{name} (not a score; make_dataset.py reads it)")
        return
    scores = RESULTS / "agent_scores.csv"
    new = not scores.exists()
    with scores.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "model", "solved", "total", "avg_tool_calls"])
        w.writerow([stamp, label, solved, len(records), f"{avg_calls:.1f}"])
    print(f"Saved results/{name} and appended to results/agent_scores.csv")


def main():
    ap = argparse.ArgumentParser(description="End-to-end bug-fixing eval for Arke Code.")
    ap.add_argument("--model", default="arke-code")
    ap.add_argument("--only", nargs="*", help="task ids to run (default: all)")
    ap.add_argument("--num-ctx", type=int, default=16384)
    ap.add_argument("--tag", default="")
    ap.add_argument("--check", action="store_true", help="validate the tasks, no model needed")
    ap.add_argument("--train", action="store_true",
                    help="run the practice tasks (evals/agent_train_tasks) to collect training "
                         "data; nothing is added to agent_scores.csv")
    args = ap.parse_args()
    if args.check:
        sys.exit(0 if check() else 1)
    try:
        requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
    except requests.exceptions.RequestException:
        sys.exit("Ollama is not running. Open the Ollama app and try again.")
    evaluate(args.model, args.only, args.num_ctx, args.tag, args.train)


if __name__ == "__main__":
    main()
