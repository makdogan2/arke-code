"""Format durations for a media player."""


def clock(seconds):
    """'M:SS' under an hour, 'H:MM:SS' from one hour. Negative is an error."""
    if seconds < 0:
        raise ValueError("negative duration")
    seconds = int(seconds)
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s}"
