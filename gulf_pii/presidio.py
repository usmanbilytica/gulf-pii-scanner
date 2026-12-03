"""Microsoft Presidio recognizers for Saudi and UAE national IDs.

Use these to find the same identifiers in free text (emails, tickets, chat
logs, LLM prompts) with Presidio's analyzer and anonymizer::

    from presidio_analyzer import AnalyzerEngine
    from gulf_pii.presidio import add_gulf_recognizers

    analyzer = AnalyzerEngine()
    add_gulf_recognizers(analyzer.registry)
    analyzer.analyze("Iqama 2345678904, Emirates ID 784-1990-1234567-6", language="en")

Entity names match the recognizers proposed upstream in
data-privacy-stack/presidio#2588, so moving to the built-in ones later needs no
change to anonymizer configuration. Requires ``pip install presidio-analyzer``.
"""

from __future__ import annotations

from presidio_analyzer import Pattern, PatternRecognizer

from .validators import is_saudi_iqama, is_saudi_national_id, is_uae_emirates_id, normalize_digits

_DIGIT = "[0-9٠-٩۰-۹]"


class SaNationalIdRecognizer(PatternRecognizer):
    """Saudi citizen National ID: 10 digits starting with 1, Luhn check digit.

    Luhn rejects only about nine in ten random numbers, so a valid checksum
    keeps the pattern score (raised by context words) and an invalid one drops
    the match.
    """

    def __init__(self, supported_language: str = "en", **kwargs):
        kwargs.setdefault("patterns", [Pattern("SA National ID (weak)", rf"\b[1١۱]{_DIGIT}{{9}}\b", 0.3)])
        kwargs.setdefault("context", ["national id", "saudi id", "id number", "civil registry",
                                      "الهوية", "رقم الهوية", "الهوية الوطنية", "السجل المدني"])
        kwargs.setdefault("supported_entity", "SA_NATIONAL_ID")
        super().__init__(supported_language=supported_language, **kwargs)

    def invalidate_result(self, pattern_text: str) -> bool:
        return not is_saudi_national_id(pattern_text)


class SaIqamaRecognizer(PatternRecognizer):
    """Saudi resident ID (Iqama): 10 digits starting with 2, Luhn check digit."""

    def __init__(self, supported_language: str = "en", **kwargs):
        kwargs.setdefault("patterns", [Pattern("SA Iqama (weak)", rf"\b[2٢۲]{_DIGIT}{{9}}\b", 0.3)])
        kwargs.setdefault("context", ["iqama", "resident id", "residence permit", "muqeem",
                                      "الإقامة", "رقم الإقامة", "هوية مقيم"])
        kwargs.setdefault("supported_entity", "SA_IQAMA")
        super().__init__(supported_language=supported_language, **kwargs)

    def invalidate_result(self, pattern_text: str) -> bool:
        return not is_saudi_iqama(pattern_text)


class AeEmiratesIdRecognizer(PatternRecognizer):
    """UAE Emirates ID: 784-YYYY-NNNNNNN-C with a plausible birth year and Luhn check digit.

    The fixed prefix, birth year and checksum together are strong evidence, so a
    valid match gets the maximum score.
    """

    def __init__(self, supported_language: str = "en", **kwargs):
        sep = r"[-\s]"
        kwargs.setdefault("patterns", [
            Pattern("AE Emirates ID (separated)",
                    rf"\b(?:784|٧٨٤){sep}{_DIGIT}{{4}}{sep}{_DIGIT}{{7}}{sep}{_DIGIT}\b", 0.5),
            Pattern("AE Emirates ID (weak)", rf"\b(?:784|٧٨٤){_DIGIT}{{12}}\b", 0.3),
        ])
        kwargs.setdefault("context", ["emirates id", "uae id", "identity card", "id number",
                                      "الهوية", "رقم الهوية", "الهوية الإماراتية", "بطاقة الهوية"])
        kwargs.setdefault("supported_entity", "AE_EMIRATES_ID")
        super().__init__(supported_language=supported_language, **kwargs)

    def validate_result(self, pattern_text: str) -> bool:
        digits = normalize_digits(pattern_text)
        return is_uae_emirates_id(digits) and 1900 <= int(digits[3:7]) <= 2099


def gulf_recognizers(supported_language: str = "en") -> list[PatternRecognizer]:
    """Return the Saudi National ID, Iqama and Emirates ID recognizers for one language."""
    return [cls(supported_language=supported_language)
            for cls in (SaNationalIdRecognizer, SaIqamaRecognizer, AeEmiratesIdRecognizer)]


def add_gulf_recognizers(registry, languages: tuple[str, ...] = ("en",)) -> None:
    """Add the Gulf recognizers to a Presidio ``RecognizerRegistry`` for each language."""
    for language in languages:
        for recognizer in gulf_recognizers(language):
            registry.add_recognizer(recognizer)
