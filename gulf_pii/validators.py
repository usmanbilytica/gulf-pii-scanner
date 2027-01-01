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


# Official ISO 3166-1 numeric country/territory codes (3 digits, zero-padded).
# Source: https://www.iso.org/iso-3166-country-codes.html
_ISO_3166_1_NUMERIC = frozenset(
    (
        "004 008 010 012 016 020 024 028 031 032 036 040 044 048 050 051 052 056 "
        "060 064 068 070 072 074 076 084 086 090 092 096 100 104 108 112 116 120 "
        "124 132 136 140 144 148 152 156 158 162 166 170 174 175 178 180 184 188 "
        "191 192 196 203 204 208 212 214 218 222 226 231 232 233 234 238 239 242 "
        "246 248 250 254 258 260 262 266 268 270 275 276 288 292 296 300 304 308 "
        "312 316 320 324 328 332 334 336 340 344 348 352 356 360 364 368 372 376 "
        "380 384 388 392 398 400 404 408 410 414 417 418 422 426 428 430 434 438 "
        "440 442 446 450 454 458 462 466 470 474 478 480 484 492 496 498 499 500 "
        "504 508 512 516 520 524 528 531 533 534 535 540 548 554 558 562 566 570 "
        "574 578 580 581 583 584 585 586 591 598 600 604 608 612 616 620 624 626 "
        "630 634 638 642 643 646 652 654 659 660 662 663 666 670 674 678 682 686 "
        "688 690 694 702 703 704 705 706 710 716 724 728 729 732 740 744 748 752 "
        "756 760 762 764 768 772 776 780 784 788 792 795 796 798 800 804 807 818 "
        "826 831 832 833 834 840 850 854 858 860 862 876 882 887 894"
    ).split()
)


def is_qatar_id(value: str) -> bool:
    """Qatar ID (QID): 11 digits with century (2/3), birth year, and ISO 3166-1 code.

    Structure (no public checksum algorithm):
      - digit 1: birth century (2 = 1900-1999, 3 = 2000-2099)
      - digits 2-3: last two digits of birth year (YY)
      - digits 4-6: 3-digit ISO 3166-1 numeric nationality code (e.g. 634 for Qatar)
      - digits 7-11: 5-digit sequence number

    Source: https://learn.microsoft.com/en-us/purview/sit-defn-qatari-id-card-number
    """
    v = normalize_digits(value)
    return len(v) == 11 and v.isdigit() and v[0] in ("2", "3") and v[3:6] in _ISO_3166_1_NUMERIC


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
    "qatar_id": is_qatar_id,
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
