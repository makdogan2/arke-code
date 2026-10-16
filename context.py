"""Tell the model which project it is working in.

Every request starts with a short note about the project: its folder name, what is at the
top level and the first lines of its README. Without it the model may answer a question
like "where does Arke Code save conversations?" from its own assumptions instead of
looking at the code in front of it.
"""

from pathlib import Path

SKIP = {".git", ".venv", "venv", "__pycache__", "node_modules", "logs", "data", "results"}
README_LINES = 12
MAX_ENTRIES = 40


def project_context(root):
    root = Path(root).resolve()
    entries = sorted(p for p in root.iterdir() if p.name not in SKIP and not p.name.startswith("."))
    names = [p.name + ("/" if p.is_dir() else "") for p in entries[:MAX_ENTRIES]]
    if len(entries) > MAX_ENTRIES:
        names.append(f"... and {len(entries) - MAX_ENTRIES} more")

    parts = [f'You are working in the project folder "{root.name}" ({root}).',
             "Top level: " + (", ".join(names) if names else "(empty)")]
    for name in ("README.md", "README.rst", "README.txt", "README"):
        readme = root / name
        if readme.is_file():
            text = readme.read_text(encoding="utf-8-sig", errors="replace")
            lines = [line for line in text.splitlines() if line.strip()][:README_LINES]
            parts.append(f"{name} begins:\n" + "\n".join(lines))
            break
    parts.append("Questions about this project, even ones that sound like questions about you, "
                 "are answered by looking at its files with your tools.")
    return "<project_context>\n" + "\n".join(parts) + "\n</project_context>"


def with_project_context(messages, root):
    """A copy of the messages with the project note in front of the first user message.
    The stored conversation history itself is not changed."""
    if not messages:
        return messages
    first = dict(messages[0])
    first["content"] = project_context(root) + "\n\n" + first["content"]
    return [first] + list(messages[1:])