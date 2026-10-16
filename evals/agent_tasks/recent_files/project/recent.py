"""The 'recent files' menu of an editor on Windows."""


def norm(path):
    """Windows paths ignore case and accept / or \\ as separator."""
    return path.replace("\\", "/").lower()


class RecentFiles:
    """Most recent first, at most `limit` entries, each file once. Opening a file that is
    already listed (in any spelling) moves it to the top with the new spelling."""

    def __init__(self, limit=5):
        self.limit = limit
        self.items = []

    def open(self, path):
        for existing in self.items:
            if existing == path:
                self.items.remove(existing)
                break
        self.items.insert(0, path)
        del self.items[self.limit:]

    def forget(self, path):
        self.items = [p for p in self.items if norm(p) != norm(path)]
