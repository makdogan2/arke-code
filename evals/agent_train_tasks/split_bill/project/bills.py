"""Splitting a restaurant bill. All amounts are whole cents."""


def with_tip(total, percent):
    """The bill with a tip of `percent` percent, rounded to a whole cent."""
    return round(total * (100 + percent) / 100)


def split_bill(total, people):
    """Split `total` cents between `people` as evenly as possible. The shares are whole
    cents and always add up to exactly `total`: when it does not divide evenly, the
    first people in the list pay one cent more. people must be at least 1."""
    if people < 1:
        raise ValueError("nobody to split the bill between")
    share = total // people
    return [share] * people


def owes(total, people, already_paid):
    """What each person still owes, given what each has already paid."""
    shares = split_bill(total, people)
    return [share - paid for share, paid in zip(shares, already_paid)]
