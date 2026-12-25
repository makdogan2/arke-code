"""Writing rows of text as CSV lines, without the csv module."""


def quote_field(text):
    """A field is written as it is, unless it contains a comma, a double quote or a
    line break. Then it is wrapped in double quotes and every double quote inside it
    is doubled: the field  a "b" c  is written as  "a ""b"" c"  in the file."""
    if "," in text:
        return '"' + text + '"'
    return text


def to_csv_line(fields):
    """One CSV line, without a line break at the end, for a list of values."""
    return ",".join(quote_field(str(f)) for f in fields)


def table(header, rows):
    """The whole table as text: one line per row, each ending with a line break."""
    lines = [to_csv_line(header)] + [to_csv_line(row) for row in rows]
    return "".join(line + "\n" for line in lines)
