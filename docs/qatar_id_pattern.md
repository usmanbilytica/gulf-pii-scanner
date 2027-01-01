# Qatar ID (QID) Pattern & Sample Output

This document describes the Qatar ID (QID) format used by `is_qatar_id()` in `gulf_pii/validators.py`, how synthetic test values are generated, and sample terminal output.

> **Important:** Never commit a real issued QID number to Git, tests, or documentation. All examples below are completely synthetic.

---

## 1. QID Structure (11 Digits)

A Qatar ID (issued by Qatar's Ministry of Interior) is an 11-digit numeric identifier:

```text
[C][YY][NNN][SSSSS]
 1  23  456  78901
```

| Position | Length | Meaning | Example |
|---|---|---|---|
| `1` | 1 digit | Birth century: `2` = 1900–1999, `3` = 2000–2099 | `2` |
| `2–3` | 2 digits | Last two digits of birth year (`YY`) | `90` (= 1990) |
| `4–6` | 3 digits | ISO 3166-1 numeric nationality code (zero-padded) | `634` (= Qatar) |
| `7–11` | 5 digits | Individual sequence number | `00001` |

- **Check digit / checksum:** None (Qatar's public QID specification does not use Luhn or a public checksum algorithm).
- **Public references:**
  - Microsoft Purview — *Qatari ID Card Number entity definition*: https://learn.microsoft.com/en-us/purview/sit-defn-qatari-id-card-number
  - ISO 3166-1 numeric country codes: https://www.iso.org/iso-3166-country-codes.html

### Common ISO 3166-1 Numeric Codes

| Code | Country |
|---|---|
| `634` | Qatar |
| `682` | Saudi Arabia |
| `784` | United Arab Emirates |
| `414` | Kuwait |
| `048` | Bahrain |
| `512` | Oman |
| `356` | India |
| `586` | Pakistan |
| `608` | Philippines |
| `818` | Egypt |
| `524` | Nepal |
| `050` | Bangladesh |

---

## 2. How `is_qatar_id()` Validates a Value

1. Normalizes Arabic-Indic and Persian digits (`٠١٢٣٤٥٦٧٨٩`) to ASCII and removes spaces, dashes, and bidi marks using `normalize_digits()`.
2. Checks that the value is **exactly 11 digits**.
3. Checks that the first digit is **`2` or `3`**.
4. Checks that digits `4–6` match one of the **249 assigned ISO 3166-1 numeric codes** (rejecting unassigned codes such as `000` or `999`).

Basic format regex (for reference):

```regex
^[23]\d{2}(?!000)\d{3}\d{5}$
```

---

## 3. Generating Synthetic Test QIDs

```python
def make_qatar_id(century: str, year: str, country: str, sequence: str) -> str:
    """Build a synthetic 11-digit Qatar ID (never use real issued IDs)."""
    return f"{century}{year}{country}{sequence}"

# Synthetic examples only:
make_qatar_id("2", "90", "634", "00001")  # "29063400001" (Qatar, 1990s)
make_qatar_id("3", "05", "356", "00002")  # "30535600002" (India, 2000s)
```

---

## 4. Sample Terminal Output

### Scanning `examples/qatar_employees.csv`

```text
$ gulf-pii scan examples/qatar_employees.csv
| Column | Personal data? | Detected type | Match rate | Name hint | Masked examples |
|---|---|---|---|---|---|
| employee_id | no | - | 0% | - | - |
| الاسم | yes | - | 0% | person_name | - |
| qatar_id | yes | qatar_id | 100% | - | 2*******001, 3*******002, ٢*******٠٠٣ |
| mobile | no | - | 0% | - | - |
| iban | no | - | 0% | - | - |
| email | yes | email | 100% | - | n**************com, p*************com, a*************com |
| department | no | - | 0% | - | - |

3 of 7 columns look like personal data: الاسم, qatar_id, email
```

### Running the Test Suite

```text
$ pytest -v
tests/test_gulf_pii.py::test_saudi_ids_need_valid_check_digit PASSED     [  9%]
tests/test_gulf_pii.py::test_arabic_indic_digits_are_understood PASSED   [ 18%]
tests/test_gulf_pii.py::test_emirates_id PASSED                          [ 27%]
tests/test_gulf_pii.py::test_qatar_id PASSED                             [ 36%]
tests/test_gulf_pii.py::test_ibans PASSED                                [ 45%]
tests/test_gulf_pii.py::test_mobiles PASSED                              [ 54%]
tests/test_gulf_pii.py::test_detect_and_mask PASSED                      [ 63%]
tests/test_gulf_pii.py::test_scan_csv PASSED                             [ 72%]
tests/test_gulf_pii.py::test_check_fails_on_validated_ids_and_masks_them PASSED [ 81%]
tests/test_gulf_pii.py::test_check_passes_synthetic_ids_with_wrong_check_digit PASSED [ 90%]
tests/test_gulf_pii.py::test_tsv_and_parquet_are_scanned SKIPPED (co...) [100%]

======================== 10 passed, 2 skipped in 0.06s =========================
```
