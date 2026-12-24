"""Identity checks shared by the tools that read or change customer data."""



def _phone_digits(value: str | None) -> str:
    """Last 10 digits, so 01012345678 and +20 101 234 5678 compare equal."""
    digits = "".join(c for c in value or "" if c.isdecimal())
    # int() maps Arabic-Indic digits to ASCII ones.
    return "".join(str(int(c)) for c in digits)[-10:]


def matches_email(value: str, email: str | None) -> bool:
    return bool(email) and value.strip().lower() == email.strip().lower()


def matches_phone(value: str, phone: str | None) -> bool:
    given = _phone_digits(value)
    return len(given) == 10 and given == _phone_digits(phone)


def matches_owner(value: str, email: str | None, phone: str | None) -> bool:
    """True when the value is the owner's full email or full phone number."""
    return matches_email(value, email) or matches_phone(value, phone)
