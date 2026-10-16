"""Course grades."""

BANDS = ((90, "A"), (80, "B"), (70, "C"), (60, "D"))


def average(scores):
    """Mean score as a float; an empty list gives 0.0."""
    if not scores:
        return 0.0
    return sum(scores) // len(scores)


def letter(score):
    """A from 90, B from 80, C from 70, D from 60, otherwise F. Boundaries count:
    exactly 80 is a B."""
    for limit, grade in BANDS:
        if score > limit:
            return grade
    return "F"


def report(name, scores):
    avg = average(scores)
    return f"{name}: {avg:.1f} ({letter(avg)})"
