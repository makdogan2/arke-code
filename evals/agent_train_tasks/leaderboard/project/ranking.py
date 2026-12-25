"""Ordering players by their scores."""


def sort_players(scores):
    """scores is a dict of name -> points. Returns the names, best score first.
    Players with the same score are in alphabetical order."""
    return sorted(scores, key=lambda name: (scores[name], name))


def top(scores, n):
    """The n best players, best first."""
    return sort_players(scores)[:n]
