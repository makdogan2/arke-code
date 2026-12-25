# Arke Code

A local, privacy-first coding assistant that runs entirely on your own GPU.
Arke Code is built on **Qwen3-Coder 30B-A3B**, served through **Ollama**, with a custom
mentor-style persona and a roadmap toward tool use, project memory and eval-gated fine-tuning.

The name comes from the Greek *arkhe*: "first principle", the starting point of everything.

## Features

- Runs 100% locally: no API keys, no data leaves your machine
- Streaming responses with conversation memory
- Works on your project through Ollama tool calling, confined to the project folder:
  - reads freely: `list_dir`, `read_file`, `grep`, `search_code`, `git_diff`
  - asks first, showing a diff or the exact command: `edit_file`, `write_file`, `run_python`,
    `run_tests` (default answer is no)
- Chat commands: `/paste`, `/long`, `/short`, `/temp`, `/clear`, `/settings`, `/good`, `/bad`, `/quit`
- Warm, concise persona defined in the `Modelfile`

## Results (v0.1)

Measured with `eval.py` on an RTX 5070 Ti, temperature 0, one attempt per task (pass@1).

| Benchmark | Score |
|-----------|-------|
| HumanEval, all 164 problems | **149 / 164 (90.9%)** |
| Custom suite, 22 tasks | **20 / 22 (90.9%)** |
| Agent eval, 6 bug-fixing tasks (hidden tests) | **5 / 6**, ~6 tool calls and ~27 s per task |
| Generation speed | ~90 tokens/s |

HumanEval is scored by this repo's own harness (the model returns the full function, which
is run against the official tests), not the official evaluation script.

What the numbers taught so far:

- **Known weaknesses:** accepts out-of-order input such as `"1m1h"` when asked to reject it, and
  writes `assert x == True` in tests even when told not to. These are the first targets for
  fine-tuning.
- **Prompt rules vs. training:** adding explicit engineering rules to the system prompt scored
  20/22 on the custom suite, the same as the plain prompt. Habits like `== True` did not
  change, which is the case for fine-tuning rather than more prompting.
- **Noise:** repeated runs of the same model differ by about one task, so a change has to win
  by more than that, across several runs, before it counts as an improvement.
- **Measure the measurement:** an early version of the harness told test-writing tasks to
  return "the complete code", which made the model paste the function under test. Fixing the
  instruction, not the model, moved that task from fail to pass.

## Try the agent

`examples/buggy_stats` is a tiny project with one failing test:

```
python assistant.py --root examples/buggy_stats
You > The tests are failing. Find the bug and fix it.
```

Arke Code runs the tests, reads the code, proposes an edit as a diff, and runs the tests
again once you approve.

## Hardware

Developed on an RTX 5070 Ti (16 GB VRAM) with 32 GB RAM.
The base model is a Mixture-of-Experts (30B total, ~3B active per token, ~18 GB),
so Ollama splits it between VRAM and system RAM and it still runs fast.

## Quick start

1. Install [Ollama](https://ollama.com)
2. `ollama pull qwen3-coder`
3. `ollama create arke-code -f Modelfile`
4. `pip install -r requirements.txt`
5. `python assistant.py` (or `python assistant.py --root path/to/your/project`)

## Evaluation

`eval.py` measures the model with numbers instead of impressions. Every training round
must beat the last recorded score before it replaces the current model.

```
python eval.py --check                        # verify the eval set itself (no model needed)
python eval.py                                # 22 custom tasks on arke-code
python eval.py --suite humaneval --limit 40   # first 40 HumanEval problems
python eval.py --model qwen3-coder --suite all
```

- **Custom suite** (`evals/custom_tasks.py`): 20 implementation and bug-fix tasks checked by
  hidden tests, plus 2 test-writing tasks. Written tests must pass on the correct function,
  catch every planted bug (mutation testing) and avoid `== True` comparisons.
- **HumanEval** ([OpenAI](https://github.com/openai/human-eval), MIT): the standard Python
  function-completion benchmark, cached in `evals/`.
- Generated code runs in a separate process with a timeout. Each run is saved under
  `results/`, and one summary line is appended to `results/scores.csv`.

### Agent eval

`agent_eval.py` scores the whole agent loop instead of single answers. Each of the 16 tasks in
`evals/agent_tasks/` is a tiny project with one planted bug and a failing test: off-by-one
slices, a shared mutable default, wrong formulas and sort keys, missing zero-padding, state
that is overwritten instead of updated, and three bugs that live in a different file from the
code their test calls, so the agent has to follow the imports. The agent gets a fresh copy and
one instruction (fix the bug without touching the tests) and runs through `engine.py`, the
same loop as the terminal and VS Code, with every action auto-approved inside a throwaway
folder, temperature 0 and a fixed seed.
A task counts as solved only if the visible tests pass, **hidden tests it never saw** also
pass, and the test files are unchanged, so test-shaped hacks and edited tests score zero.

```
python agent_eval.py --check   # every task fails as shipped and passes with its reference fix
python agent_eval.py           # run all tasks; appends to results/agent_scores.csv
python agent_eval.py --train   # run the practice tasks to collect training data (not a score)
```

There are two sets of tasks and they never mix. The 23 tasks in `evals/agent_tasks/` are the
score: nothing is trained on them. The 12 tasks in `evals/agent_train_tasks/` (unit conversion,
a cart discount, CSV quoting, shipping tiers, word wrap, password rules, hex colours, splitting
a bill, undo, a leaderboard, order totals, file names) are practice: `make_dataset.py` turns
solved runs of these, and only these, into training data. Without the split a fine-tuned model
would be graded on bug fixes it had been trained on. The practice tasks also stay clear of the
custom suite's topics. `--check` covers both sets and fails if a practice task has the id of a
scored one.

## Project memory (Phase 3)

`rag.py` splits every `.py` file into functions and methods (with Python's `ast` module) and
Markdown into 40-line windows, embeds each piece with `nomic-embed-text`, and keeps the
vectors in `.arke_index.json` inside the project. A search embeds the question and returns the
pieces with the highest cosine similarity. The index refreshes itself: only files whose size or
modification time changed are embedded again. The agent reaches it through the `search_code`
tool, then reads the hits with `read_file`; for exact names, `grep` is still the better tool.

```
ollama pull nomic-embed-text
python rag.py search "where are file paths checked so the model cannot leave the project folder"
```

## VS Code (Phase 4, in progress)

`vscode-arke/` is a VS Code extension with a chat view in the side bar. Edits open their diff
beside the chat and wait for *Allow*, selected code can be explained or fixed from the
right-click menu, and 👍 / 👎 under each answer rate it for the training data. It talks to
`arke_server.py`, which runs the same agent loop as the terminal (`engine.py`) and exchanges
one JSON message per line on stdin/stdout. Install steps are in
[vscode-arke/README.md](vscode-arke/README.md).

## Training data (Phase 5, in progress)

Arke Code collects its own fine-tuning data instead of borrowing a generic dataset:

- `assistant.py` logs every exchange to `logs/` (local only, gitignored; `--no-log` turns it off).
  Type `/good` or `/bad` after an answer to rate it.
- `make_dataset.py` turns solved runs of the practice tasks (`agent_eval.py --train`; hidden
  tests passed, tests untouched; runs of the scored tasks are left out and counted) and
  `/good`-rated chats into `data/sft.jsonl`, in the chat + tool-call format used by Unsloth and
  TRL, with the Modelfile's system prompt in front. Only the rated turn of a chat is kept, so
  unrated answers earlier in the same conversation are not learned from.

### Training rounds

```
python train_round.py --base unsloth/Qwen2.5-Coder-14B-Instruct --dry-run   # check, train nothing
python train_round.py --base unsloth/Qwen2.5-Coder-14B-Instruct             # train the next round
python round_history.py                                                     # rounds and their scores
python -m unittest test_rounds                                              # no GPU needed
```

- `train_round.py` trains one QLoRA adapter on `data/sft.jsonl` with
  [Unsloth](https://github.com/unslothai/unsloth) and writes `rounds/round-NNN/adapter/`
  (gitignored) and `rounds/round-NNN/round.json`: base model, a fingerprint of the data, the
  settings and the final training loss. Only the assistant's turns are learned from. An example
  longer than `--max-seq-len` stops the run instead of being cut short. `--base` has no default:
  where to train (a 30B model in the cloud or a 14B model locally) is still open.
- `round_history.py` puts every round next to its `eval.py` and `agent_eval.py` scores, with the
  untrained model in the first row. It only shows the numbers; it does not decide what is kept.
- **Not done yet:** the training step has not run on a GPU (its tests use stand-ins for the
  libraries), and turning an adapter into an Ollama model (GGUF export, `ollama create`) is not
  automated. Round N is scored under the model name `arke-code-rNNN`.

## Project structure

| File | Purpose |
|------|---------|
| `assistant.py` | Terminal chat client: commands, prompts and printing |
| `engine.py` | The agent loop (Ollama REST API, tool calls, logging); yields events, never prints |
| `arke_server.py` | The agent for editors: JSON lines on stdin/stdout, confirmations sent to the editor |
| `vscode-arke/` | VS Code extension: chat view, diff before every edit, rating buttons |
| `tests/` | Agent loop tests with a fake Ollama: `python -m unittest discover tests` |
| `tools.py` | Project tools confined to the workspace; changes and runs need confirmation |
| `examples/buggy_stats/` | Small project with a planted bug, for trying the agent |
| `eval.py`, `evals/` | Evaluation harness, custom tasks and cached HumanEval data |
| `agent_eval.py`, `evals/agent_tasks/` | End-to-end bug-fixing eval with hidden tests |
| `evals/agent_train_tasks/` | 12 practice bug-fixing tasks, the only agent runs that become training data |
| `make_dataset.py` | Builds fine-tuning data from solved agent runs and `/good` chats |
| `train_round.py` | One training round: QLoRA adapter and a round record in `rounds/` |
| `round_history.py` | Table of training rounds next to their eval scores |
| `test_rounds.py` | Tests for the two round scripts (no GPU, no Ollama) |
| `test_dataset.py` | Tests for `make_dataset.py` on made-up logs and agent runs |
| `test_agent_eval.py` | Tests that scored and practice tasks stay apart, with a stand-in for Ollama |
| `.github/workflows/tests.yml` | Runs the tests and both `--check` commands at every push (Windows and Linux) |
| `rag.py`, `embed_demo.py` | Code search by meaning: chunking by function, embeddings, cosine similarity |
| `Modelfile` | Base model, system prompt and parameters |
| `training_data.py`, `training_data.json` | Small hand-written dataset from early experiments |
| `finetune.py` | QLoRA fine-tuning script from early experiments (4-bit, LoRA r=16, gradient checkpointing) |

## Roadmap

- [x] **Phase 0:** Ollama-based assistant with a custom persona
- [x] **Phase 1:** Evaluation suite (custom tasks + HumanEval) with a recorded baseline
- [x] **Phase 2:** Agentic tools: read, search, edit, run tests and git diff with confirmation;
  agent eval that scores bug fixing end to end
- [x] **Phase 3:** Project memory: `search_code` finds functions by meaning (nomic-embed-text,
  incremental index)
- [ ] **Phase 4:** VS Code integration: extension with chat view, confirmed edits, selection
  commands and rating buttons done; trial in daily use pending
- [ ] **Phase 5:** Continuous, eval-gated fine-tuning (QLoRA, GGUF export, back into Ollama)

## History

The project started as **Icarus**, a series of experiments fine-tuning Qwen models with LoRA/QLoRA
on a single 16 GB GPU. Along the way it hit CUDA out-of-memory errors, device mismatches and
100 MB GitHub file limits, and each fix shaped the current design: serve a strong base model
locally, measure everything, and only keep fine-tunes that beat the baseline.
