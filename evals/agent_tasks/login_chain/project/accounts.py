"""Account storage (in memory)."""

from validators import normalize_email, normalize_name


class AccountStore:
    def __init__(self):
        self._users = {}  # normalized email -> display name

    def register(self, email, name):
        key = normalize_email(email)
        if key in self._users:
            raise ValueError("already registered")
        self._users[key] = normalize_name(name)

    def find(self, email):
        """Display name for this email, or None."""
        return self._users.get(normalize_email(email))

    def __len__(self):
        return len(self._users)
