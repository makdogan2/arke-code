"""Request handling for the account service."""

from accounts import AccountStore

store = AccountStore()


def handle(request):
    """request: {"action": "register" | "login", "email": ..., "name": ...}.
    Returns (status code, message)."""
    try:
        action = request.get("action")
        if action == "register":
            store.register(request["email"], request.get("name", ""))
            return 201, "created"
        if action == "login":
            name = store.find(request["email"])
            if name is None:
                return 404, "no such user"
            return 200, f"welcome {name}"
        return 400, "unknown action"
    except KeyError as e:
        return 400, f"missing field {e}"
    except ValueError as e:
        return 400, str(e)
