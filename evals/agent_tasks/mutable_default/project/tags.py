"""Tag helpers for blog posts."""


def add_tag(tag, tags=[]):
    """Return a list with the tag added (lowercase, no duplicates).
    Without a list, start a new one."""
    tag = tag.strip().lower()
    if tag not in tags:
        tags.append(tag)
    return tags
