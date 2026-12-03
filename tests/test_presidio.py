import pytest

pytest.importorskip("presidio_analyzer")

from gulf_pii.presidio import (  # noqa: E402
    AeEmiratesIdRecognizer,
    SaIqamaRecognizer,
    SaNationalIdRecognizer,
)


def _found(recognizer, text):
    return [(r.entity_type, text[r.start:r.end], r.score)
            for r in recognizer.analyze(text, recognizer.supported_entities)]


def test_saudi_ids_in_english_and_arabic_text():
    assert _found(SaNationalIdRecognizer(), "Applicant ID 1087654321 verified") == [
        ("SA_NATIONAL_ID", "1087654321", 0.3)]
    assert _found(SaIqamaRecognizer(), "رقم الإقامة ٢٣٤٥٦٧٨٩٠٤") == [("SA_IQAMA", "٢٣٤٥٦٧٨٩٠٤", 0.3)]


def test_wrong_check_digit_is_dropped():
    assert _found(SaNationalIdRecognizer(), "Order 1087654320") == []
    assert _found(SaIqamaRecognizer(), "Invoice 2345678905") == []


def test_emirates_id_is_validated_to_full_confidence():
    assert _found(AeEmiratesIdRecognizer(), "Emirates ID: 784-1990-1234567-6") == [
        ("AE_EMIRATES_ID", "784-1990-1234567-6", 1.0)]
    assert _found(AeEmiratesIdRecognizer(), "784-1990-1234567-5") == []
    assert _found(AeEmiratesIdRecognizer(), "784-0990-1234567-8") == []  # implausible birth year


def test_registry_helper_adds_all_three():
    from presidio_analyzer import RecognizerRegistry

    from gulf_pii.presidio import add_gulf_recognizers

    registry = RecognizerRegistry()
    add_gulf_recognizers(registry)
    entities = {r.supported_entities[0] for r in registry.recognizers}
    assert entities == {"SA_NATIONAL_ID", "SA_IQAMA", "AE_EMIRATES_ID"}
