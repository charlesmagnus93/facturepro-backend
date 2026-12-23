import re

TOGO_PREFIX = "228"
TOGO_LOCAL_LENGTH = 8


def phone_variants(phone: str) -> list[str]:
    """Écritures en chiffres seuls d'un même numéro, avec et sans indicatif du Togo."""

    digits = re.sub(r"\D", "", phone).removeprefix("00")

    if len(digits) == TOGO_LOCAL_LENGTH + len(TOGO_PREFIX):
        digits = digits.removeprefix(TOGO_PREFIX)

    if len(digits) != TOGO_LOCAL_LENGTH:
        return [digits, f"00{digits}"] if digits else []

    return [digits, f"{TOGO_PREFIX}{digits}", f"00{TOGO_PREFIX}{digits}"]
