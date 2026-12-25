"""The text of the scoreboard shown at the end of a game."""
from ranking import sort_players


def render(scores):
    """One line per player, best first, like "1. ada 30"."""
    lines = []
    for place, name in enumerate(sort_players(scores), 1):
        lines.append(f"{place}. {name} {scores[name]}")
    return "\n".join(lines)


def winner(scores):
    """The name of the best player, or None when nobody played."""
    order = sort_players(scores)
    return order[0] if order else None
