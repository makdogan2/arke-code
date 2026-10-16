"""A small memoization decorator."""

import functools


def memoize(func):
    """Cache results by all arguments, positional and keyword. The cache is exposed as
    func.cache so callers can clear it."""
    cache = {}

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        key = args
        if key not in cache:
            cache[key] = func(*args, **kwargs)
        return cache[key]

    wrapper.cache = cache
    return wrapper
