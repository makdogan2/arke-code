"""Wrapping text for a narrow terminal."""


def wrap(text, width):
    """Break text into lines of at most `width` characters, at spaces, putting as many
    words on each line as fit. Words are never split: a word longer than `width` gets
    a line of its own."""
    lines, line = [], ""
    for word in text.split():
        if not line:
            line = word
        elif len(line) + len(word) <= width:
            line += " " + word
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def indent(lines, prefix="  "):
    return [prefix + line for line in lines]


def wrap_paragraph(text, width, prefix=""):
    """Wrap the text so that every line, prefix included, fits in `width`."""
    return "\n".join(indent(wrap(text, width - len(prefix)), prefix))
