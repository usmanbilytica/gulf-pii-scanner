"""Validators for personal identifiers used in Saudi Arabia and the UAE.

Each validator returns True only when the value has the right shape AND passes
its check-digit rule, so random 10-digit numbers are not mistaken for IDs.
"""

from __future__ import annotations

import re

_ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_digits(value: str) -> str:
    """Convert Arabic-Indic and Persian digits to ASCII and drop separators."""
    value = str(value).translate(_ARABIC_INDIC)
    return re.sub(r"[\s\-‏‎]", "", value)


def luhn_valid(digits: str) -> bool:
    """Standard Luhn (mod 10) check over a string of digits."""
    if not digits.isdigit() or len(digits) < 2:
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def is_saudi_national_id(value: str) -> bool:
    """Saudi citizen National ID: 10 digits, starts with 1, valid check digit."""
    v = normalize_digits(value)
    return len(v) == 10 and v.isdigit() and v[0] == "1" and luhn_valid(v)


def is_saudi_iqama(value: str) -> bool:
    """Saudi resident ID (Iqama): 10 digits, starts with 2, valid check digit."""
    v = normalize_digits(value)
    return len(v) == 10 and v.isdigit() and v[0] == "2" and luhn_valid(v)


def is_uae_emirates_id(value: str) -> bool:
    """UAE Emirates ID: 15 digits starting with 784, valid Luhn check digit."""
    v = normalize_digits(value)
    return len(v) == 15 and v.isdigit() and v.startswith("784") and luhn_valid(v)


_IBAN_LENGTHS = {"SA": 24, "AE": 23, "QA": 29, "KW": 30, "BH": 22, "OM": 23}


def iban_valid(value: str) -> bool:
    """ISO 13616 IBAN check (mod 97) for GCC country codes."""
    v = re.sub(r"\s", "", str(value)).upper()
    country = v[:2]
    if _IBAN_LENGTHS.get(country) != len(v) or not v[2:4].isdigit():
        return False
    if not re.fullmatch(r"[A-Z0-9]+", v):
        return False
    rearranged = v[4:] + v[:4]
    numeric = "".join(str(int(c, 36)) for c in rearranged)
    return int(numeric) % 97 == 1


def is_saudi_iban(value: str) -> bool:
    return str(value).strip().upper().startswith("SA") and iban_valid(value)


def is_uae_iban(value: str) -> bool:
    return str(value).strip().upper().startswith("AE") and iban_valid(value)


_SA_MOBILE = re.compile(r"^(?:\+?966|00966|0)?5\d{8}$")
_AE_MOBILE = re.compile(r"^(?:\+?971|00971|0)?5[0-9]\d{7}$")


def is_saudi_mobile(value: str) -> bool:
    return bool(_SA_MOBILE.match(normalize_digits(value).replace("(", "").replace(")", "")))


def is_uae_mobile(value: str) -> bool:
    return bool(_AE_MOBILE.match(normalize_digits(value).replace("(", "").replace(")", "")))


_EMAIL = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def is_email(value: str) -> bool:
    return bool(_EMAIL.match(str(value).strip()))


# Ordered from most to least specific so a value is labelled once.
DETECTORS = {
    "saudi_national_id": is_saudi_national_id,
    "saudi_iqama": is_saudi_iqama,
    "uae_emirates_id": is_uae_emirates_id,
    "saudi_iban": is_saudi_iban,
    "uae_iban": is_uae_iban,
    "saudi_mobile": is_saudi_mobile,
    "uae_mobile": is_uae_mobile,
    "email": is_email,
}


def detect(value: str) -> str | None:
    """Return the first identifier type that matches the value, or None."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    for name, check in DETECTORS.items():
        if check(text):
            return name
    return None
