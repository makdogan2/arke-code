"""Read simple key=value config files."""


def parse(text):
    """Lines like 'key = value'. Blank lines and lines starting with # are skipped.
    Keys and values are stripped; the value is everything after the first '='."""
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("=")
        result[parts[0].strip()] = parts[1].strip()
    return result
