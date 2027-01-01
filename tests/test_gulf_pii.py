import csv

from gulf_pii import (
    detect,
    is_qatar_id,
    is_saudi_iban,
    is_saudi_iqama,
    is_saudi_mobile,
    is_saudi_national_id,
    is_uae_emirates_id,
    is_uae_iban,
    is_uae_mobile,
    mask,
    scan_csv,
    to_markdown,
)
from gulf_pii.validators import luhn_valid


def with_check_digit(body: str) -> str:
    """Append the Luhn check digit that makes `body` valid."""
    for d in "0123456789":
        if luhn_valid(body + d):
            return body + d
    raise AssertionError("no check digit found")


SA_ID = with_check_digit("108765432")
IQAMA = with_check_digit("234567891")
EID = with_check_digit("78419901234567")


def test_saudi_ids_need_valid_check_digit():
    assert is_saudi_national_id(SA_ID)
    bad = SA_ID[:-1] + str((int(SA_ID[-1]) + 1) % 10)
    assert not is_saudi_national_id(bad)
    assert is_saudi_iqama(IQAMA)
    assert not is_saudi_national_id(IQAMA)  # residents start with 2, citizens with 1


def test_arabic_indic_digits_are_understood():
    arabic = SA_ID.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
    assert is_saudi_national_id(arabic)


def test_emirates_id():
    assert is_uae_emirates_id(EID)
    assert is_uae_emirates_id(f"{EID[:3]}-{EID[3:7]}-{EID[7:14]}-{EID[14]}")
    assert not is_uae_emirates_id("123" + EID[3:])


def make_qatar_id(century: str, year: str, country: str, sequence: str) -> str:
    """Build a synthetic 11-digit Qatar ID (never use real issued IDs)."""
    return f"{century}{year}{country}{sequence}"


def test_qatar_id():
    qid_1990s = make_qatar_id("2", "90", "634", "00001")  # Qatar, born 1990
    qid_2000s = make_qatar_id("3", "05", "356", "00002")  # India, born 2005
    assert is_qatar_id(qid_1990s)
    assert is_qatar_id(qid_2000s)
    assert detect(qid_1990s) == "qatar_id"

    # Arabic-Indic digits are normalized
    arabic_qid = qid_1990s.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
    assert is_qatar_id(arabic_qid)

    # Invalid century digit, length, or ISO 3166-1 numeric code
    assert not is_qatar_id(make_qatar_id("1", "90", "634", "00001"))
    assert not is_qatar_id(make_qatar_id("4", "90", "634", "00001"))
    assert not is_qatar_id(make_qatar_id("2", "90", "000", "00001"))
    assert not is_qatar_id(make_qatar_id("2", "90", "999", "00001"))
    assert not is_qatar_id(qid_1990s[:-1])  # 10 digits
    assert not is_qatar_id(qid_1990s + "0")  # 12 digits


def test_ibans():
    assert is_saudi_iban("SA03 8000 0000 6080 1016 7519")
    assert not is_saudi_iban("SA03 8000 0000 6080 1016 7518")
    assert is_uae_iban("AE070331234567890123456")
    assert not is_uae_iban("SA0380000000608010167519")


def test_mobiles():
    for n in ["0551234567", "+966551234567", "966 55 123 4567", "00966551234567"]:
        assert is_saudi_mobile(n), n
    assert not is_saudi_mobile("0112345678")  # Riyadh landline
    assert is_uae_mobile("+971501234567")


def test_detect_and_mask():
    assert detect(SA_ID) == "saudi_national_id"
    assert detect("hello") is None
    assert detect("usman@example.com") == "email"
    assert mask("1087654321") == "1******321"


def test_scan_csv(tmp_path):
    path = tmp_path / "people.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "الاسم", "national_id", "mobile", "city"])
        w.writerow(["C1", "محمد", SA_ID, "0551234567", "Riyadh"])
        w.writerow(["C2", "سارة", IQAMA, "+966501112233", "Jeddah"])
    findings = {f.column: f for f in scan_csv(str(path))}
    assert findings["national_id"].is_personal
    assert findings["mobile"].detected_type == "saudi_mobile"
    assert findings["الاسم"].name_hint == "person_name"
    assert not findings["city"].is_personal
    assert not findings["customer_id"].is_personal
    assert "national_id" in to_markdown(list(findings.values()))


def _write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def test_check_fails_on_validated_ids_and_masks_them(tmp_path, capsys):
    from gulf_pii.cli import main

    leaky = tmp_path / "customers.csv"
    _write_csv(leaky, ["ref_no", "city"], [[SA_ID, "Riyadh"], [IQAMA, "Jeddah"]])
    assert main(["check", str(leaky)]) == 1
    out = capsys.readouterr().out
    assert "ref_no" in out and "saudi_national_id" in out
    assert SA_ID not in out  # the report never prints a full ID


def test_check_passes_synthetic_ids_with_wrong_check_digit(tmp_path):
    from gulf_pii.cli import main

    fixture = tmp_path / "fixture.csv"
    bad = SA_ID[:-1] + str((int(SA_ID[-1]) + 1) % 10)
    _write_csv(fixture, ["national_id", "phone"], [[bad, "0551234567"]])
    assert main(["check", str(fixture)]) == 0
    assert main(["check", "--strict", str(fixture)]) == 1  # mobile numbers block only in strict mode


def test_tsv_and_parquet_are_scanned(tmp_path):
    import pytest

    from gulf_pii import scan_file

    tsv = tmp_path / "data.tsv"
    tsv.write_text(f"id\tname\n{EID}\tAli\n", encoding="utf-8")
    assert scan_file(str(tsv))[0].detected_type == "uae_emirates_id"

    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq

    pq.write_table(pa.table({"iban": ["SA0380000000608010167519"], "n": [1]}), tmp_path / "d.parquet")
    findings = scan_file(str(tmp_path / "d.parquet"))
    assert findings[0].detected_type == "saudi_iban"
