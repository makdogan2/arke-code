"""Run one training round (Phase 5): data/sft.jsonl -> a QLoRA adapter and a round record.

Usage:
    python train_round.py --base unsloth/Qwen2.5-Coder-14B-Instruct --dry-run   # check, train nothing
    python train_round.py --base unsloth/Qwen2.5-Coder-14B-Instruct             # train the next round

A round gets the next free number. Round 3 writes
    rounds/round-003/adapter/     the LoRA adapter (gitignored)
    rounds/round-003/round.json   what was trained on what: base model, a fingerprint of the
                                  data, the settings, the final training loss
round.json is written once, after training has finished, so a folder without one is a round
that did not finish. Its number is not used again.

Not automated yet: turning the adapter into an Ollama model (GGUF export, `ollama create`).
The round expects that model to be called arke-code-r003: eval.py and agent_eval.py score it
under that name, and round_history.py finds the scores by it.

Training needs Unsloth (https://github.com/unslothai/unsloth) on a Windows or Linux machine
with a GPU. Everything before the training step, and --dry-run, runs with plain Python.
The Unsloth calls follow its "Qwen2.5 Coder (14B) Conversational" notebook as it was on
14 Dec 2026. They have NOT been run on a GPU yet.
"""

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).parent
ROUNDS = ROOT / "rounds"
ROLES = {"system", "user", "assistant", "tool"}

# Settings that stay fixed, with the values of Unsloth's notebook.
# The ones worth changing between rounds are command-line arguments.
BATCH_SIZE = 1
GRAD_ACCUM = 4
WARMUP_STEPS = 5
WEIGHT_DECAY = 0.001
TARGET_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
PACKAGES = ("unsloth", "torch", "transformers", "trl", "peft")


def load_examples(path):
    """Read the training file. Stops at the first line a trainer could not use."""
    if not path.exists():
        sys.exit(f"{shown(path)} not found. Build it first: python make_dataset.py")
    examples = []
    # Read line by line: str.splitlines() would also split at characters such as U+2028,
    # which can sit inside a JSON string.
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                sys.exit(f"{path.name}, line {n}: not valid JSON")
            messages = row.get("messages") if isinstance(row, dict) else None
            if not isinstance(messages, list) or not messages:
                sys.exit(f'{path.name}, line {n}: no "messages" list')
            for m in messages:
                if not isinstance(m, dict) or m.get("role") not in ROLES:
                    sys.exit(f"{path.name}, line {n}: a message without a known role")
            examples.append(row)
    if not examples:
        sys.exit(f"{path.name} has no examples. Collect some first (agent_eval.py, /good chats), "
                 "then run make_dataset.py")
    return examples


def next_round_number(folder):
    """One more than the highest round-NNN in the folder, finished or not."""
    highest = 0
    if folder.is_dir():
        for entry in folder.iterdir():
            m = re.fullmatch(r"round-(\d+)", entry.name)
            if m:
                highest = max(highest, int(m.group(1)))
    return highest + 1


def shown(path):
    """A path as it goes into round.json: relative to the repo, never a full personal path."""
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.name


def versions(names):
    """Installed version of each package, None where it is not installed."""
    found = {}
    for name in names:
        try:
            found[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            found[name] = None
    return found


def train_adapter(examples, base, round_dir, s):
    """The only part that needs a GPU: QLoRA with Unsloth.

    Creates round_dir, saves the adapter into it and returns (steps, final training loss).
    Not run on a GPU yet; test_rounds.py runs it against stand-ins for the libraries.
    """
    from unsloth import FastLanguageModel  # Unsloth asks to be imported before transformers
    from unsloth.chat_templates import train_on_responses_only
    from datasets import Dataset
    from transformers import DataCollatorForSeq2Seq
    from trl import SFTConfig, SFTTrainer

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=base,
        max_seq_length=s["max_seq_length"],
        dtype=None,          # let Unsloth pick (bf16 on recent cards)
        load_in_4bit=True,   # the Q of QLoRA: the frozen base model is held in 4 bits
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=s["lora_rank"],
        target_modules=TARGET_MODULES,
        lora_alpha=s["lora_alpha"],
        lora_dropout=0,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=s["seed"],
        use_rslora=False,
        loftq_config=None,
    )

    # Each example becomes one string in the model's own chat format. The tokenizer's own
    # template is used (not Unsloth's get_chat_template) because it knows how to write the
    # tool list, the tool calls and the tool results. The text is built here, from the plain
    # Python dicts: a Dataset of nested messages would give every tool call every other
    # call's argument names, filled with None.
    texts = [tokenizer.apply_chat_template(ex["messages"], tools=ex.get("tools"),
                                           tokenize=False, add_generation_prompt=False)
             for ex in examples]
    lengths = [len(tokenizer(text)["input_ids"]) for text in texts]
    too_long = sum(n > s["max_seq_length"] for n in lengths)
    if too_long:
        sys.exit(f"{too_long} of {len(texts)} examples are longer than --max-seq-len "
                 f"{s['max_seq_length']} (the longest has {max(lengths)} tokens). The trainer "
                 "would cut their ends off, so nothing was trained. Raise --max-seq-len.")

    round_dir.mkdir(parents=True)
    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=Dataset.from_dict({"text": texts}),
        dataset_text_field="text",
        max_seq_length=s["max_seq_length"],
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer),
        packing=False,
        args=SFTConfig(
            per_device_train_batch_size=s["batch_size"],
            gradient_accumulation_steps=s["grad_accum"],
            warmup_steps=s["warmup_steps"],
            num_train_epochs=s["epochs"],
            learning_rate=s["learning_rate"],
            logging_steps=1,
            optim="paged_adamw_8bit",
            weight_decay=s["weight_decay"],
            lr_scheduler_type="linear",
            seed=s["seed"],
            output_dir=str(round_dir / "trainer"),
            report_to="none",
        ),
    )
    # Learn only from what the assistant wrote: the system prompt, the user's turns and the
    # tool results (the template writes those inside a user turn) are masked out of the loss.
    # The two markers are the ChatML turn headers Qwen uses. The notebook lets Unsloth guess
    # them; they are given here because get_chat_template is not used.
    trainer = train_on_responses_only(trainer, instruction_part="<|im_start|>user\n",
                                      response_part="<|im_start|>assistant\n")
    result = trainer.train()

    model.save_pretrained(str(round_dir / "adapter"))
    tokenizer.save_pretrained(str(round_dir / "adapter"))
    return result.global_step, result.training_loss


def main():
    ap = argparse.ArgumentParser(description="Run one training round: QLoRA on data/sft.jsonl "
                                             "with Unsloth.")
    ap.add_argument("--base", required=True,
                    help="Hugging Face id of the model to train on, "
                         "e.g. unsloth/Qwen2.5-Coder-14B-Instruct")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "sft.jsonl",
                    help="training file written by make_dataset.py")
    ap.add_argument("--epochs", type=float, default=1.0, help="passes over the data")
    ap.add_argument("--lr", type=float, default=2e-4, help="learning rate")
    ap.add_argument("--rank", type=int, default=16,
                    help="LoRA rank; alpha is set to the same number")
    ap.add_argument("--max-seq-len", type=int, default=2048,
                    help="longest example in tokens; a longer one stops the run")
    ap.add_argument("--seed", type=int, default=3407)
    ap.add_argument("--note", default="", help="one line about this round, kept in round.json")
    ap.add_argument("--dry-run", action="store_true",
                    help="check the data and the settings, train nothing, write nothing")
    args = ap.parse_args()
    for name, value in (("--epochs", args.epochs), ("--lr", args.lr), ("--rank", args.rank),
                        ("--max-seq-len", args.max_seq_len)):
        if not value > 0:
            ap.error(f"{name} must be above 0")

    examples = load_examples(args.data)
    digest = hashlib.sha256(args.data.read_bytes()).hexdigest()
    n_agent = sum(str(ex.get("source", "")).startswith("agent:") for ex in examples)
    n_chat = sum(str(ex.get("source", "")).startswith("chat:") for ex in examples)

    number = next_round_number(ROUNDS)
    round_dir = ROUNDS / f"round-{number:03d}"
    ollama_model = f"arke-code-r{number:03d}"
    settings = {
        "epochs": args.epochs, "learning_rate": args.lr,
        "lora_rank": args.rank, "lora_alpha": args.rank,
        "max_seq_length": args.max_seq_len, "batch_size": BATCH_SIZE,
        "grad_accum": GRAD_ACCUM, "warmup_steps": WARMUP_STEPS,
        "weight_decay": WEIGHT_DECAY, "seed": args.seed,
    }

    print(f"Round {number}")
    print(f"  base model : {args.base}")
    print(f"  data       : {shown(args.data)}, {len(examples)} examples "
          f"({n_agent} agent, {n_chat} chat), sha256 {digest[:12]}")
    print(f"  settings   : {args.epochs:g} epochs, lr {args.lr:g}, LoRA rank {args.rank}, "
          f"up to {args.max_seq_len} tokens, seed {args.seed}")
    print(f"  output     : {shown(round_dir)}")
    if args.dry_run:
        print("\nDry run: nothing trained, nothing written.")
        return

    started = time.time()
    try:
        steps, loss = train_adapter(examples, args.base, round_dir, settings)
    except ImportError as e:
        sys.exit(f"Cannot train here: {e}. Training needs Unsloth on a Windows or Linux machine "
                 "with a GPU. --dry-run checks the data without it.")
    minutes = (time.time() - started) / 60

    record = {
        "round": number,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "base_model": args.base,
        "ollama_model": ollama_model,
        "data": {"file": shown(args.data), "sha256": digest, "examples": len(examples),
                 "agent": n_agent, "chat": n_chat},
        "settings": settings,
        "train": {"steps": steps, "loss": round(loss, 4), "minutes": round(minutes, 1)},
        "versions": versions(PACKAGES),
        "note": args.note,
    }
    (round_dir / "round.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")

    print(f"\nRound {number} trained: {steps} steps, loss {loss:.4f}, {minutes:.1f} min")
    print(f"Saved {shown(round_dir)}/adapter and {shown(round_dir)}/round.json")
    print(f"\nNot automated yet: making the Ollama model {ollama_model} from the adapter "
          "(GGUF export, ollama create).")
    print("Once that model exists, score the round and look at the table:")
    print(f"  python eval.py --model {ollama_model} --suite custom")
    print(f"  python eval.py --model {ollama_model} --suite humaneval --limit 164")
    print(f"  python agent_eval.py --model {ollama_model}")
    print("  python round_history.py")


if __name__ == "__main__":
    main()
