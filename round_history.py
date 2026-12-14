"""Show every training round next to its eval scores, as one table (Phase 5).

Usage:
    python round_history.py                                   # print the table
    python round_history.py --baseline arke-code@prompt-v3    # another untrained row
    python round_history.py --out rounds/HISTORY.md           # also write it to a file

Reads
    rounds/round-NNN/round.json   written by train_round.py
    results/scores.csv            written by eval.py
    results/agent_scores.csv      written by agent_eval.py

The first row is the untrained model, the one every round has to beat. A round's scores are
the rows whose `model` column is exactly the round's Ollama model name (arke-code-r003), so
score a round without --tag. The baseline is matched the same way: exactly --baseline.

A cell shows passed/total of one run. When the same model ran the same suite several times,
it shows the average of the runs that have the newest run's total, and how many they were:
"20.5/22 (2 runs)". Runs with another total (an older --limit) are left out of that cell.
"-" means no run.

This table only shows the numbers. It does not decide whether a round is kept.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ROUNDS = ROOT / "rounds"
RESULTS = ROOT / "results"


def read_scores(path, passed_column, suite=None):
    """A score file as a list of (model, suite, passed, total) in file order.
    None when the file is not there. `suite` names the suite of a file without that column."""
    if not path.exists():
        return None
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for n, row in enumerate(csv.DictReader(f), 2):
            try:
                rows.append((row["model"], suite or row["suite"],
                             int(row[passed_column]), int(row["total"])))
            except (KeyError, TypeError, ValueError):
                sys.exit(f"{path.name}, line {n}: expected the columns model, "
                         f"{passed_column} and total, with whole numbers")
    return rows


def cell(rows, model, suite):
    """The score of one model on one suite as text."""
    runs = [(passed, total) for m, s, passed, total in rows if m == model and s == suite]
    if not runs:
        return "-"
    total = runs[-1][1]
    same = [passed for passed, t in runs if t == total]
    if len(same) == 1:
        return f"{same[0]}/{total}"
    return f"{sum(same) / len(same):.1f}/{total} ({len(same)} runs)"


def load_rounds(folder):
    """Two lists: (folder name, round record) sorted by round number, and the names of the
    round folders without a round.json."""
    rounds, unfinished = [], []
    if folder.is_dir():
        for path in sorted(folder.iterdir()):
            if not (path.is_dir() and re.fullmatch(r"round-\d+", path.name)):
                continue
            record = path / "round.json"
            if not record.exists():
                unfinished.append(path.name)
                continue
            try:
                rounds.append((path.name, json.loads(record.read_text(encoding="utf-8"))))
            except json.JSONDecodeError:
                sys.exit(f"{path.name}/round.json is not valid JSON")
    rounds.sort(key=lambda item: int(item[0].split("-")[1]))
    return rounds, unfinished


def markdown_table(header, rows):
    """A Markdown table with padded columns, so it also reads well in a terminal."""
    widths = [max(len(line[i]) for line in [header] + rows) for i in range(len(header))]
    def line(cells):
        return "| " + " | ".join(c.ljust(w) for c, w in zip(cells, widths)) + " |"
    rule = "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    return "\n".join([line(header), rule] + [line(r) for r in rows])


def build(baseline):
    """The table and the notes under it, as one string."""
    scores = read_scores(RESULTS / "scores.csv", "passed")
    agent = read_scores(RESULTS / "agent_scores.csv", "solved", suite="agent")
    rounds, unfinished = load_rounds(ROUNDS)

    notes = []
    if scores is None:
        notes.append("results/scores.csv not found (written by eval.py)")
    if agent is None:
        notes.append("results/agent_scores.csv not found (written by agent_eval.py)")
    all_rows = (scores or []) + (agent or [])

    models = [baseline]
    for name, r in rounds:
        try:
            models.append(r["ollama_model"])
        except (KeyError, TypeError):
            sys.exit(f"{name}/round.json has no \"ollama_model\"")
    suites = ["custom", "humaneval"]
    if any(m in models and s == "all" for m, s, _, _ in all_rows):
        suites.append("all")
    suites.append("agent")

    header = ["Round", "Date", "Model", "Base model", "Examples", "Train loss"] + suites
    table = [["base", "-", baseline, "-", "-", "-"] + [cell(all_rows, baseline, s) for s in suites]]
    for name, r in rounds:
        try:
            row = [str(r["round"]), str(r["date"])[:10], r["ollama_model"], r["base_model"],
                   str(r["data"]["examples"]), f"{r['train']['loss']:.4f}"]
        except (KeyError, TypeError, ValueError) as e:
            sys.exit(f"{name}/round.json cannot be read: {type(e).__name__} {e}")
        table.append(row + [cell(all_rows, r["ollama_model"], s) for s in suites])

    if not rounds:
        notes.append("no finished rounds yet (train_round.py writes them)")
    for name in unfinished:
        notes.append(f"{name} has no round.json: its training did not finish")
    if all_rows and not any(m == baseline for m, _, _, _ in all_rows):
        notes.append(f"no scores for the baseline '{baseline}': "
                     "--baseline must be a model name exactly as the score files have it")

    text = markdown_table(header, table)
    if notes:
        text += "\n\n" + "\n".join(f"note: {n}" for n in notes)
    return text + "\n"


def main():
    ap = argparse.ArgumentParser(description="Table of training rounds and their eval scores.")
    ap.add_argument("--baseline", default="arke-code",
                    help="the untrained model's name exactly as in the score files")
    ap.add_argument("--out", type=Path,
                    help="also write the table to this file (replaced if it exists)")
    args = ap.parse_args()

    text = build(args.baseline)
    print(text, end="")
    if args.out:
        args.out.write_text(text, encoding="utf-8", newline="\n")
        print(f"\nWritten to {args.out}")


if __name__ == "__main__":
    main()
