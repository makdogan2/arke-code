"""Parse sensor exports: one 'sensor,value' pair per line."""


def read_values(text):
    """The numeric values, in order. The header line, blank lines, # comments and
    malformed lines are skipped."""
    values = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(",")
        try:
            values.append(float(parts[0]))
        except (ValueError, IndexError):
            continue  # header or malformed line
    return values
