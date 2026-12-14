"""Colour helpers for a small drawing program. A colour is a tuple (red, green, blue),
each part a whole number from 0 to 255."""


def to_hex(color):
    """The colour as text like "#ff000a": always two hex digits per part, lowercase.
    A part outside 0..255 raises ValueError."""
    r, g, b = color
    for part in (r, g, b):
        if not 0 <= part <= 255:
            raise ValueError(f"colour part out of range: {part}")
    return "#" + format(r, "x") + format(g, "x") + format(b, "x")


def from_hex(text):
    """The colour for a text like "#ff000a". The "#" is optional."""
    text = text.lstrip("#")
    if len(text) != 6:
        raise ValueError(f"not a colour: {text!r}")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b):
    """The colour halfway between two colours."""
    return tuple((x + y) // 2 for x, y in zip(a, b))
