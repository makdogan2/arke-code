"""Tests for train_round.py and round_history.py.

    python -m unittest test_rounds

No GPU, no Unsloth and no Ollama needed. Both scripts run as copies in an empty temp folder,
so the real rounds/, results/ and data/ are never touched.

train_round.py's training step is run against stand-ins for unsloth, datasets, transformers
and trl (written into the temp folder by this file). The stand-ins accept exactly the
argument names Unsloth's notebook uses and write down what they were given. That proves the
script's own logic (what text is trained on, when the folder is made, what goes into
round.json) and catches a mistyped argument name. It does NOT prove the real libraries
behave the same: only a run on a GPU does.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
BASE = "unsloth/Some-Coder-14B"

# ------------------------------------------------------------------ stand-ins

FAKE_UNSLOTH = '''
import json
from pathlib import Path

LOG = Path(__file__).parent.parent / "calls.json"


def record(name, **kwargs):
    calls = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    calls.append([name, kwargs])
    LOG.write_text(json.dumps(calls), encoding="utf-8")


def render(messages, tools):
    turns = ["<|im_start|>" + m["role"] + "\\n" + m.get("content", "") for m in messages]
    return " ".join(turns) + " tools=" + str(len(tools or []))


class Tokenizer:
    def apply_chat_template(self, messages, *, tools, tokenize, add_generation_prompt):
        record("apply_chat_template", tokenize=tokenize,
               add_generation_prompt=add_generation_prompt)
        return render(messages, tools)

    def __call__(self, text):
        return {"input_ids": text.split()}

    def save_pretrained(self, folder):
        Path(folder).mkdir(parents=True, exist_ok=True)
        (Path(folder) / "tokenizer.json").write_text("{}", encoding="utf-8")


class Model:
    def save_pretrained(self, folder):
        Path(folder).mkdir(parents=True, exist_ok=True)
        (Path(folder) / "adapter_config.json").write_text("{}", encoding="utf-8")


class FastLanguageModel:
    @staticmethod
    def from_pretrained(*, model_name, max_seq_length, dtype, load_in_4bit):
        record("from_pretrained", model_name=model_name, max_seq_length=max_seq_length,
               dtype=dtype, load_in_4bit=load_in_4bit)
        return Model(), Tokenizer()

    @staticmethod
    def get_peft_model(model, *, r, target_modules, lora_alpha, lora_dropout, bias,
                       use_gradient_checkpointing, random_state, use_rslora, loftq_config):
        record("get_peft_model", r=r, target_modules=target_modules, lora_alpha=lora_alpha,
               lora_dropout=lora_dropout, bias=bias,
               use_gradient_checkpointing=use_gradient_checkpointing,
               random_state=random_state, use_rslora=use_rslora, loftq_config=loftq_config)
        return model
'''

FAKE_CHAT_TEMPLATES = '''
from unsloth import record


def train_on_responses_only(trainer, *, instruction_part, response_part):
    record("train_on_responses_only", instruction_part=instruction_part,
           response_part=response_part)
    return trainer
'''

FAKE_DATASETS = '''
class Dataset:
    @classmethod
    def from_dict(cls, columns):
        d = cls()
        d.columns = columns
        return d
'''

FAKE_TRANSFORMERS = '''
class DataCollatorForSeq2Seq:
    def __init__(self, *, tokenizer):
        self.tokenizer = tokenizer
'''

FAKE_TRL = '''
import os
from collections import namedtuple
from pathlib import Path

from unsloth import record

TrainOutput = namedtuple("TrainOutput", "global_step training_loss metrics")


class SFTConfig:
    def __init__(self, *, per_device_train_batch_size, gradient_accumulation_steps, warmup_steps,
                 num_train_epochs, learning_rate, logging_steps, optim, weight_decay,
                 lr_scheduler_type, seed, output_dir, report_to):
        record("SFTConfig", per_device_train_batch_size=per_device_train_batch_size,
               gradient_accumulation_steps=gradient_accumulation_steps,
               warmup_steps=warmup_steps, num_train_epochs=num_train_epochs,
               learning_rate=learning_rate, logging_steps=logging_steps, optim=optim,
               weight_decay=weight_decay, lr_scheduler_type=lr_scheduler_type, seed=seed,
               output_dir=Path(output_dir).as_posix(), report_to=report_to)


class SFTTrainer:
    def __init__(self, *, model, tokenizer, train_dataset, dataset_text_field, max_seq_length,
                 data_collator, packing, args):
        assert isinstance(args, SFTConfig)
        record("SFTTrainer", texts=train_dataset.columns[dataset_text_field],
               max_seq_length=max_seq_length, packing=packing,
               round_folder_exists=Path("rounds").is_dir())

    def train(self):
        record("train")
        if os.environ.get("FAKE_TRAIN_FAILS"):
            raise RuntimeError("out of memory (made up by the test)")
        return TrainOutput(7, 0.43214321, {})
'''

# What an `import unsloth` looks like on a machine without it. Written into the temp folder
# so the test behaves the same on a machine that does have Unsloth (it must never train).
NO_UNSLOTH = 'raise ImportError("No module named \'unsloth\'")\n'

TOOLS = [{"type": "function", "function": {"name": "read_file", "parameters": {}}}]
EXAMPLES = [
    {"messages": [{"role": "system", "content": "Be kind."},
                  {"role": "user", "content": "Fix the bug."},
                  {"role": "assistant", "content": "",
                   "tool_calls": [{"type": "function",
                                   "function": {"name": "read_file",
                                                "arguments": {"path": "a.py"}}}]},
                  {"role": "tool", "name": "read_file", "content": "x = 1"},
                  {"role": "assistant", "content": "Fixed it."}],
     "tools": TOOLS, "source": "agent:median"},
    {"messages": [{"role": "user", "content": "What is a list?"},
                  {"role": "assistant", "content": "An ordered collection."}],
     "tools": TOOLS, "source": "chat:20261201-1"},
    {"messages": [{"role": "user", "content": "Hi"},
                  {"role": "assistant", "content": "Hello!"}],
     "tools": TOOLS, "source": "agent:slugify"},
]
# The three texts the stand-in tokenizer makes of EXAMPLES, written out by hand.
TEXTS = [
    "<|im_start|>system\nBe kind. <|im_start|>user\nFix the bug. <|im_start|>assistant\n "
    "<|im_start|>tool\nx = 1 <|im_start|>assistant\nFixed it. tools=1",
    "<|im_start|>user\nWhat is a list? <|im_start|>assistant\nAn ordered collection. tools=1",
    "<|im_start|>user\nHi <|im_start|>assistant\nHello! tools=1",
]


class ScriptCase(unittest.TestCase):
    """Copies the two scripts into an empty temp folder and runs them there."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="arke_rounds_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for name in ("train_round.py", "round_history.py"):
            shutil.copy(HERE / name, self.tmp / name)

    def run_script(self, *args, env=None):
        full_env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        full_env.update(env or {})
        return subprocess.run([sys.executable, *args], cwd=self.tmp, capture_output=True,
                              text=True, encoding="utf-8", env=full_env, timeout=120)

    def write_data(self, rows=EXAMPLES, text=None):
        (self.tmp / "data").mkdir(exist_ok=True)
        if text is None:
            text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        (self.tmp / "data" / "sft.jsonl").write_text(text, encoding="utf-8", newline="\n")

    def install_fakes(self):
        (self.tmp / "unsloth").mkdir()
        (self.tmp / "unsloth" / "__init__.py").write_text(FAKE_UNSLOTH, encoding="utf-8")
        (self.tmp / "unsloth" / "chat_templates.py").write_text(FAKE_CHAT_TEMPLATES,
                                                                encoding="utf-8")
        (self.tmp / "datasets.py").write_text(FAKE_DATASETS, encoding="utf-8")
        (self.tmp / "transformers.py").write_text(FAKE_TRANSFORMERS, encoding="utf-8")
        (self.tmp / "trl.py").write_text(FAKE_TRL, encoding="utf-8")

    def calls(self):
        return json.loads((self.tmp / "calls.json").read_text(encoding="utf-8"))

    def assert_stops(self, proc, *words):
        """The script ended with a message, not a traceback, and the message has these words."""
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn("Traceback", proc.stderr)
        for word in words:
            self.assertIn(word, proc.stderr)


# ---------------------------------------------------------------- train_round

class TestTrainRoundChecks(ScriptCase):
    """Everything before the training step: no stand-ins, plain Python."""

    def test_help(self):
        proc = self.run_script("train_round.py", "--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--dry-run", proc.stdout)
        self.assertEqual(list(self.tmp.glob("rounds")), [])

    def test_base_is_required(self):
        self.write_data()
        self.assert_stops(self.run_script("train_round.py", "--dry-run"), "--base")

    def test_missing_data(self):
        proc = self.run_script("train_round.py", "--base", BASE)
        self.assert_stops(proc, "sft.jsonl", "not found", "make_dataset.py")
        self.assertFalse((self.tmp / "rounds").exists())

    def test_bad_lines_are_named(self):
        good = json.dumps(EXAMPLES[1])
        cases = [
            (good + "\n{not json\n", "line 2", "not valid JSON"),
            (good + "\n\n" + '{"tools": []}' + "\n", "line 3", '"messages"'),
            ('{"messages": []}\n', "line 1", '"messages"'),
            ("[1, 2]\n", "line 1", '"messages"'),
            ('{"messages": [{"role": "robot", "content": "x"}]}\n', "line 1", "known role"),
            ('{"messages": ["hello"]}\n', "line 1", "known role"),
        ]
        for text, where, what in cases:
            with self.subTest(text=text):
                self.write_data(text=text)
                proc = self.run_script("train_round.py", "--base", BASE, "--dry-run")
                self.assert_stops(proc, where, what)

    def test_empty_data(self):
        self.write_data(text="\n\n")
        proc = self.run_script("train_round.py", "--base", BASE, "--dry-run")
        self.assert_stops(proc, "no examples")

    def test_refused_numbers(self):
        self.write_data()
        for flag in ("--epochs", "--lr", "--rank", "--max-seq-len"):
            for value in ("0", "-1"):
                with self.subTest(flag=flag, value=value):
                    proc = self.run_script("train_round.py", "--base", BASE, flag, value)
                    self.assert_stops(proc, flag, "above 0")
        self.assertFalse((self.tmp / "rounds").exists())

    def test_dry_run_prints_the_plan_and_writes_nothing(self):
        self.write_data()
        before = sorted(p.name for p in self.tmp.iterdir())
        proc = self.run_script("train_round.py", "--base", BASE, "--dry-run")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Round 1\n", proc.stdout)
        self.assertIn(BASE, proc.stdout)
        self.assertIn("data/sft.jsonl, 3 examples (2 agent, 1 chat)", proc.stdout)
        self.assertIn("rounds/round-001", proc.stdout)
        self.assertIn("nothing trained, nothing written", proc.stdout)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), before)

    def test_a_line_separator_inside_a_string_does_not_split_the_line(self):
        row = {"messages": [{"role": "user", "content": "a\u2028b\x85c"},
                            {"role": "assistant", "content": "ok"}]}
        self.write_data(rows=[row])
        proc = self.run_script("train_round.py", "--base", BASE, "--dry-run")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("1 examples", proc.stdout)

    def test_without_unsloth_it_stops_in_one_sentence(self):
        self.write_data()
        (self.tmp / "unsloth.py").write_text(NO_UNSLOTH, encoding="utf-8")
        proc = self.run_script("train_round.py", "--base", BASE)
        self.assert_stops(proc, "Cannot train here", "unsloth", "--dry-run")
        self.assertFalse((self.tmp / "rounds").exists())


class TestTrainRoundTraining(ScriptCase):
    """The training step against the stand-ins."""

    def setUp(self):
        super().setUp()
        self.install_fakes()
        self.write_data()

    def test_a_round_from_start_to_end(self):
        proc = self.run_script("train_round.py", "--base", BASE, "--epochs", "2", "--lr", "1e-4",
                               "--rank", "8", "--max-seq-len", "64", "--seed", "5",
                               "--note", "first try")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        round_dir = self.tmp / "rounds" / "round-001"
        self.assertTrue((round_dir / "adapter" / "adapter_config.json").exists())
        self.assertTrue((round_dir / "adapter" / "tokenizer.json").exists())

        record = json.loads((round_dir / "round.json").read_text(encoding="utf-8"))
        import hashlib
        digest = hashlib.sha256((self.tmp / "data" / "sft.jsonl").read_bytes()).hexdigest()
        self.assertEqual(sorted(record["versions"]),
                         ["peft", "torch", "transformers", "trl", "unsloth"])
        self.assertRegex(record["date"], r"^\d{4}-\d\d-\d\d \d\d:\d\d$")
        self.assertGreaterEqual(record["train"].pop("minutes"), 0)
        del record["versions"], record["date"]
        self.assertEqual(record, {
            "round": 1,
            "base_model": BASE,
            "ollama_model": "arke-code-r001",
            "data": {"file": "data/sft.jsonl", "sha256": digest, "examples": 3,
                     "agent": 2, "chat": 1},
            "settings": {"epochs": 2.0, "learning_rate": 0.0001, "lora_rank": 8, "lora_alpha": 8,
                         "max_seq_length": 64, "batch_size": 1, "grad_accum": 4,
                         "warmup_steps": 5, "weight_decay": 0.001, "seed": 5},
            "train": {"steps": 7, "loss": 0.4321},
            "note": "first try",
        })
        self.assertIn("Round 1 trained: 7 steps, loss 0.4321", proc.stdout)
        self.assertIn("python eval.py --model arke-code-r001 --suite custom", proc.stdout)
        self.assertIn("python agent_eval.py --model arke-code-r001", proc.stdout)

        calls = self.calls()
        self.assertEqual([name for name, _ in calls],
                         ["from_pretrained", "get_peft_model", "apply_chat_template",
                          "apply_chat_template", "apply_chat_template", "SFTConfig",
                          "SFTTrainer", "train_on_responses_only", "train"])
        by_name = dict(calls)
        self.assertEqual(by_name["from_pretrained"],
                         {"model_name": BASE, "max_seq_length": 64, "dtype": None,
                          "load_in_4bit": True})
        self.assertEqual(by_name["get_peft_model"],
                         {"r": 8, "lora_alpha": 8, "lora_dropout": 0, "bias": "none",
                          "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj",
                                             "gate_proj", "up_proj", "down_proj"],
                          "use_gradient_checkpointing": "unsloth", "random_state": 5,
                          "use_rslora": False, "loftq_config": None})
        self.assertEqual(by_name["apply_chat_template"],
                         {"tokenize": False, "add_generation_prompt": False})
        self.assertEqual(by_name["SFTConfig"],
                         {"per_device_train_batch_size": 1, "gradient_accumulation_steps": 4,
                          "warmup_steps": 5, "num_train_epochs": 2.0, "learning_rate": 0.0001,
                          "logging_steps": 1, "optim": "paged_adamw_8bit", "weight_decay": 0.001,
                          "lr_scheduler_type": "linear", "seed": 5,
                          "output_dir": by_name["SFTConfig"]["output_dir"], "report_to": "none"})
        self.assertTrue(by_name["SFTConfig"]["output_dir"].endswith("rounds/round-001/trainer"))
        self.assertEqual(by_name["SFTTrainer"],
                         {"texts": TEXTS, "max_seq_length": 64, "packing": False,
                          "round_folder_exists": True})
        self.assertEqual(by_name["train_on_responses_only"],
                         {"instruction_part": "<|im_start|>user\n",
                          "response_part": "<|im_start|>assistant\n"})

    def test_the_default_settings(self):
        proc = self.run_script("train_round.py", "--base", BASE)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        record = json.loads((self.tmp / "rounds" / "round-001" / "round.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual(record["settings"],
                         {"epochs": 1.0, "learning_rate": 0.0002, "lora_rank": 16,
                          "lora_alpha": 16, "max_seq_length": 2048, "batch_size": 1,
                          "grad_accum": 4, "warmup_steps": 5, "weight_decay": 0.001,
                          "seed": 3407})
        self.assertEqual(record["note"], "")

    def test_round_numbers_go_up_and_are_never_reused(self):
        self.assertEqual(self.run_script("train_round.py", "--base", BASE).returncode, 0)
        self.assertEqual(self.run_script("train_round.py", "--base", BASE).returncode, 0)
        (self.tmp / "rounds" / "round-007").mkdir()      # a round that did not finish
        (self.tmp / "rounds" / "notes").mkdir()          # not a round
        (self.tmp / "rounds" / "round-099-old").mkdir()  # not a round either
        proc = self.run_script("train_round.py", "--base", BASE)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        made = sorted(p.parent.name for p in (self.tmp / "rounds").glob("*/round.json"))
        self.assertEqual(made, ["round-001", "round-002", "round-008"])
        record = json.loads((self.tmp / "rounds" / "round-008" / "round.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual((record["round"], record["ollama_model"]), (8, "arke-code-r008"))

    def test_an_example_longer_than_the_limit_stops_before_anything_is_made(self):
        # The stand-in tokenizer counts words: the examples have 16, 10 and 5.
        proc = self.run_script("train_round.py", "--base", BASE, "--max-seq-len", "15")
        self.assert_stops(proc, "1 of 3 examples", "--max-seq-len 15", "longest has 16")
        self.assertFalse((self.tmp / "rounds").exists())
        self.assertNotIn("SFTTrainer", [name for name, _ in self.calls()])

    def test_an_example_exactly_at_the_limit_is_trained(self):
        proc = self.run_script("train_round.py", "--base", BASE, "--max-seq-len", "16")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((self.tmp / "rounds" / "round-001" / "round.json").exists())

    def test_a_failed_training_leaves_no_round_record(self):
        proc = self.run_script("train_round.py", "--base", BASE, env={"FAKE_TRAIN_FAILS": "1"})
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("out of memory", proc.stderr)
        round_dir = self.tmp / "rounds" / "round-001"
        self.assertTrue(round_dir.is_dir())
        self.assertFalse((round_dir / "round.json").exists())
        self.assertFalse((round_dir / "adapter").exists())
        # The next run does not reuse the number.
        proc = self.run_script("train_round.py", "--base", BASE)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((self.tmp / "rounds" / "round-002" / "round.json").exists())

    def test_examples_without_tools(self):
        rows = [{"messages": EXAMPLES[2]["messages"], "source": "chat:x"},
                {"messages": EXAMPLES[2]["messages"], "tools": [], "source": "chat:y"}]
        self.write_data(rows=rows)
        proc = self.run_script("train_round.py", "--base", BASE)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        texts = dict(self.calls())["SFTTrainer"]["texts"]
        self.assertEqual(texts, ["<|im_start|>user\nHi <|im_start|>assistant\nHello! tools=0"] * 2)


# -------------------------------------------------------------- round_history

SCORES_HEADER = "date,model,suite,passed,total,percent,tok_per_s\n"
AGENT_HEADER = "date,model,solved,total,avg_tool_calls\n"


def round_record(number, loss, examples=3, date="2026-12-20 18:05", base=BASE):
    return {"round": number, "date": date, "base_model": base,
            "ollama_model": f"arke-code-r{number:03d}",
            "data": {"file": "data/sft.jsonl", "sha256": "0" * 64, "examples": examples,
                     "agent": examples - 1, "chat": 1},
            "settings": {}, "train": {"steps": 7, "loss": loss, "minutes": 1.0},
            "versions": {}, "note": ""}


class TestRoundHistory(ScriptCase):

    def add_round(self, number, loss, **kwargs):
        folder = self.tmp / "rounds" / f"round-{number:03d}"
        folder.mkdir(parents=True)
        (folder / "round.json").write_text(json.dumps(round_record(number, loss, **kwargs)),
                                           encoding="utf-8")

    def write_results(self, scores=None, agent=None):
        (self.tmp / "results").mkdir(exist_ok=True)
        if scores is not None:
            (self.tmp / "results" / "scores.csv").write_text(SCORES_HEADER + scores,
                                                             encoding="utf-8")
        if agent is not None:
            (self.tmp / "results" / "agent_scores.csv").write_text(AGENT_HEADER + agent,
                                                                   encoding="utf-8")

    def test_help(self):
        proc = self.run_script("round_history.py", "--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--baseline", proc.stdout)

    def test_nothing_on_disk_yet(self):
        proc = self.run_script("round_history.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, (
            "| Round | Date | Model     | Base model | Examples | Train loss | custom | humaneval | agent |\n"
            "|-------|------|-----------|------------|----------|------------|--------|-----------|-------|\n"
            "| base  | -    | arke-code | -          | -        | -          | -      | -         | -     |\n"
            "\n"
            "note: results/scores.csv not found (written by eval.py)\n"
            "note: results/agent_scores.csv not found (written by agent_eval.py)\n"
            "note: no finished rounds yet (train_round.py writes them)\n"))

    def test_the_whole_table(self):
        self.add_round(1, 0.8123, examples=37)
        self.add_round(2, 0.5, examples=52, date="2027-01-03 09:00")
        (self.tmp / "rounds" / "round-003").mkdir()                  # did not finish
        (self.tmp / "rounds" / "notes").mkdir()                      # not a round
        self.write_results(
            scores=("20261008-1200,arke-code,custom,20,22,90.9,91\n"
                    "20261008-1300,arke-code,humaneval,36,40,90.0,90\n"       # older --limit
                    "20261009-1300,arke-code,humaneval,149,164,90.9,90\n"
                    "20261010-0900,arke-code@prompt-v2,custom,19,22,86.4,90\n"  # another label
                    "20261220-1900,arke-code-r001,custom,21,22,95.5,60\n"
                    "20261220-1930,arke-code-r001,custom,20,22,90.9,60\n"
                    "20261220-2000,arke-code-r001,humaneval,150,164,91.5,60\n"
                    "20270103-1000,arke-code-r002,custom,18,22,81.8,60\n"),
            agent=("20261014-1500,arke-code,5,6,6.0\n"
                   "20261220-2100,arke-code-r001,6,6,5.5\n"
                   "20261220-2130,arke-code-r001,4,6,7.0\n"
                   "20261220-2200,arke-code-r001,5,6,6.0\n"))
        proc = self.run_script("round_history.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, (
            "| Round | Date       | Model          | Base model             | Examples | Train loss | custom           | humaneval | agent          |\n"
            "|-------|------------|----------------|------------------------|----------|------------|------------------|-----------|----------------|\n"
            "| base  | -          | arke-code      | -                      | -        | -          | 20/22            | 149/164   | 5/6            |\n"
            "| 1     | 2026-12-20 | arke-code-r001 | unsloth/Some-Coder-14B | 37       | 0.8123     | 20.5/22 (2 runs) | 150/164   | 5.0/6 (3 runs) |\n"
            "| 2     | 2027-01-03 | arke-code-r002 | unsloth/Some-Coder-14B | 52       | 0.5000     | 18/22            | -         | -              |\n"
            "\n"
            "note: round-003 has no round.json: its training did not finish\n"))

    def test_another_baseline_and_the_all_suite(self):
        self.add_round(1, 0.25)
        self.write_results(
            scores=("20261008-1200,arke-code,custom,20,22,90.9,91\n"
                    "20261010-0900,arke-code@prompt-v3,custom,19,22,86.4,90\n"
                    "20261220-1900,arke-code-r001,all,55,62,88.7,60\n"),
            agent="")
        proc = self.run_script("round_history.py", "--baseline", "arke-code@prompt-v3")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, (
            "| Round | Date       | Model               | Base model             | Examples | Train loss | custom | humaneval | all   | agent |\n"
            "|-------|------------|---------------------|------------------------|----------|------------|--------|-----------|-------|-------|\n"
            "| base  | -          | arke-code@prompt-v3 | -                      | -        | -          | 19/22  | -         | -     | -     |\n"
            "| 1     | 2026-12-20 | arke-code-r001      | unsloth/Some-Coder-14B | 3        | 0.2500     | -      | -         | 55/62 | -     |\n"))

    def test_runs_with_an_older_total_are_not_counted(self):
        self.write_results(
            scores=("20261008-1300,arke-code,humaneval,36,40,90.0,90\n"
                    "20261009-1300,arke-code,humaneval,149,164,90.9,90\n"
                    "20261009-1400,arke-code,humaneval,152,164,92.7,90\n"),
            agent="")
        proc = self.run_script("round_history.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("| 150.5/164 (2 runs) |", proc.stdout)

    def test_an_all_row_of_the_baseline_alone_adds_the_column(self):
        self.add_round(1, 0.25)
        self.write_results(scores="20261010-0900,arke-code@prompt-v3,all,50,62,80.6,90\n",
                           agent="")
        proc = self.run_script("round_history.py", "--baseline", "arke-code@prompt-v3")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertTrue(lines[0].endswith("| custom | humaneval | all   | agent |"), lines[0])
        self.assertTrue(lines[2].endswith("| -      | -         | 50/62 | -     |"), lines[2])
        self.assertTrue(lines[3].endswith("| -      | -         | -     | -     |"), lines[3])

    def test_an_all_row_of_a_model_that_is_not_shown_adds_no_column(self):
        self.add_round(1, 0.25)
        self.write_results(scores="20261008-1200,other-model,all,50,62,80.6,91\n", agent="")
        proc = self.run_script("round_history.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("| all ", proc.stdout)
        self.assertIn("note: no scores for the baseline 'arke-code'", proc.stdout)

    def test_rounds_are_sorted_by_number_not_by_name(self):
        # As names, "round-1000" comes before "round-999".
        for number in (1000, 2, 999):
            self.add_round(number, 0.5)
        proc = self.run_script("round_history.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        first_cells = [line.split("|")[1].strip() for line in proc.stdout.splitlines()[2:6]]
        self.assertEqual(first_cells, ["base", "2", "999", "1000"])

    def test_out_writes_the_same_table(self):
        self.add_round(1, 0.8123)
        self.write_results(scores="20261008-1200,arke-code,custom,20,22,90.9,91\n", agent="")
        (self.tmp / "HISTORY.md").write_text("old", encoding="utf-8")
        proc = self.run_script("round_history.py", "--out", "HISTORY.md")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        written = (self.tmp / "HISTORY.md").read_bytes()
        self.assertNotIn(b"\r", written)
        table = written.decode("utf-8")
        self.assertTrue(table.startswith("| Round "))
        self.assertTrue(table.endswith("| 0.8123     | -      | -         | -     |\n"))
        self.assertEqual(proc.stdout, table + "\nWritten to HISTORY.md\n")

    def test_broken_files_are_named(self):
        self.add_round(1, 0.5)
        self.write_results(scores="20261008-1200,arke-code,custom,twenty,22,90.9,91\n")
        self.assert_stops(self.run_script("round_history.py"), "scores.csv, line 2")

        self.write_results(scores="", agent="20261014-1500,arke-code,5\n")
        self.assert_stops(self.run_script("round_history.py"), "agent_scores.csv, line 2")

        self.write_results(scores="", agent="")
        record = self.tmp / "rounds" / "round-001" / "round.json"
        record.write_text("{half", encoding="utf-8")
        self.assert_stops(self.run_script("round_history.py"), "round-001/round.json",
                          "not valid JSON")
        record.write_text('{"round": 1, "ollama_model": "arke-code-r001"}', encoding="utf-8")
        self.assert_stops(self.run_script("round_history.py"), "round-001/round.json",
                          "cannot be read")
        record.write_text('{"round": 1}', encoding="utf-8")
        self.assert_stops(self.run_script("round_history.py"), "round-001/round.json",
                          "ollama_model")


if __name__ == "__main__":
    unittest.main()
