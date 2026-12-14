"""Helpers for saving files without overwriting anything."""


def split_extension(name):
    """("report", ".txt") for "report.txt", and ("notes", "") when there is no
    extension. A leading dot is part of the name: ".gitignore" has no extension."""
    dot = name.rfind(".")
    if dot <= 0:
        return name, ""
    return name[:dot], name[dot:]


def unique_name(name, existing):
    """A name that is not in `existing`. The name itself when it is free; otherwise a
    counter goes in front of the extension: "report (1).txt", then "report (2).txt",
    always the lowest counter that is free."""
    if name not in existing:
        return name
    stem, extension = split_extension(name)
    counter = 1
    while f"{name} ({counter})" in existing:
        counter += 1
    return f"{name} ({counter})"


def is_hidden(name):
    return name.startswith(".")
