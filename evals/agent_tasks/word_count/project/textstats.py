"""Small text statistics."""


def word_count(text):
    """Number of words; any run of whitespace separates words."""
    return len(text.split(" "))


def average_word_length(text):
    words = text.split()
    return sum(len(w) for w in words) / len(words) if words else 0.0
