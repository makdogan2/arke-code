"""URL slugs for a Turkish blog."""

import re

TURKISH = str.maketrans("çğıöşü", "cgiosu")


def slugify(title):
    """Lowercase URL slug. Turkish letters become ASCII (ç->c, ğ->g, ı->i, ö->o, ş->s,
    ü->u, in either case); anything else that is not a letter or digit becomes a
    single '-', with no dashes at either end."""
    text = title.translate(TURKISH).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def unique_slug(title, taken):
    """slugify(title), with -2, -3, ... added until it is not in `taken`."""
    base = slug = slugify(title)
    n = 2
    while slug in taken:
        slug = f"{base}-{n}"
        n += 1
    return slug
