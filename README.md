# gulf-pii-scanner

**Find Saudi and UAE personal data in your tables before it ends up in a dashboard, a data lake or an LLM prompt.**

[![tests](https://github.com/usmanbilytica/gulf-pii-scanner/actions/workflows/tests.yml/badge.svg)](https://github.com/usmanbilytica/gulf-pii-scanner/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![pre-commit hook](https://img.shields.io/badge/pre--commit-hook-orange)
[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-Gulf%20PII%20Guard-blue?logo=github)](https://github.com/marketplace/actions/gulf-pii-guard)

Every data or AI project in Saudi Arabia now starts with the same question: *which columns hold personal data?* Saudi Arabia's Personal Data Protection Law (PDPL) and the National Data Management Office (NDMO) standards expect you to know, classify and protect them. Most teams answer by reading column names, which misses `ref_no` columns full of national IDs and flags `customer_id` columns that are harmless.

`gulf-pii-scanner` looks at the **values**, and it validates them properly:

| Identifier | How it is checked |
|---|---|
| Saudi National ID | 10 digits, starts with `1`, valid check digit |
| Saudi Iqama (resident ID) | 10 digits, starts with `2`, valid check digit |
| UAE Emirates ID | 15 digits, starts with `784`, valid Luhn check digit, dashes allowed |
| Saudi / UAE IBAN (plus QA, KW, BH, OM) | Correct length per country and ISO 13616 mod-97 check |
| Saudi / UAE mobile | `05…`, `+966 5…`, `00971 5…` and other common formats |
| Email | Standard pattern |
| Names, birth dates, addresses, nationality | Column-name hints in **English and Arabic** (`الاسم`، `العنوان`، `الجنسية`) |

**In CI:** add [Gulf PII Guard](https://github.com/marketplace/actions/gulf-pii-guard) from GitHub Marketplace and any pull request that commits a real Saudi or UAE ID fails, with only masked values in the log. [Setup below.](#stop-personal-data-before-it-is-committed)

It also understands **Arabic-Indic digits** (`٠٥٥١٢٣٤٥٦٧`), which most PII tools silently skip.

Because every ID is checked against its check digit, a random 10-digit order number is not reported as a national ID. Fewer false alarms means people actually trust the report.

## Quick start

```bash
pip install git+https://github.com/usmanbilytica/gulf-pii-scanner
gulf-pii scan examples/employees.csv
```

```
| Column      | Personal data? | Detected type                   | Match rate | Name hint   | Masked examples                    |
|-------------|----------------|---------------------------------|------------|-------------|------------------------------------|
| employee_id | no             | -                               | 0%         | -           | -                                  |
| الاسم        | yes            | -                               | 0%         | person_name | -                                  |
| national_id | yes            | saudi_national_id, saudi_iqama  | 100%       | -           | 1******674, 2******232, 1******439 |
| mobile      | yes            | saudi_mobile                    | 100%       | -           | 0******567, +************233, ...  |
| iban        | yes            | saudi_iban                      | 100%       | -           | S********************519           |
| email       | yes            | email                           | 100%       | -           | a*************com, ...             |
| department  | no             | -                               | 0%         | -           | -                                  |

5 of 7 columns look like personal data: الاسم, national_id, mobile, iban, email
```

Examples are **masked in the report**, so the scan output itself is safe to share with your data governance office.

Add `--json` for machine-readable output, for example to feed a data catalog such as OpenMetadata or DataHub.

## Stop personal data before it is committed

Real customer extracts end up in Git more often than anyone admits: a sample CSV for a demo, a fixture for a test, a "temporary" export for an analyst. Once pushed, the data sits in history and in every clone.

`gulf-pii check` is a guardrail for that moment. It exits with status 1 when a CSV, TSV or Parquet file holds a **validated** National ID, Iqama, Emirates ID or GCC IBAN, and prints only masked examples:

```
$ gulf-pii check examples/employees.csv
examples/employees.csv: personal data found
  column 'national_id': saudi_iqama, saudi_national_id (e.g. 1******674, 2******232, 1******439)
  column 'iban': saudi_iban (e.g. S********************519, S********************519)
```

Mobile numbers and emails are common in test fixtures, so they block only with `--strict`. Synthetic IDs with a wrong check digit pass, which makes safe test data easy: change the last digit.

**pre-commit** (`.pre-commit-config.yaml`):

```yaml
repos:
  - repo: https://github.com/usmanbilytica/gulf-pii-scanner
    rev: v0.3.0
    hooks:
      - id: gulf-pii
```

**GitHub Actions**:

```yaml
- uses: actions/checkout@v4
- uses: actions/setup-python@v5
  with:
    python-version: "3.12"
- uses: usmanbilytica/gulf-pii-scanner@v0.3.0
  with:
    paths: "data/**/*.csv data/**/*.parquet"
```

Parquet needs the optional extra: `pip install "gulf-pii-scanner[parquet] @ git+https://github.com/usmanbilytica/gulf-pii-scanner"`.

## Use it with Microsoft Presidio

For free text (emails, support tickets, chat logs, LLM prompts) use [Presidio](https://github.com/data-privacy-stack/presidio) with the Gulf recognizers from this package. They apply the same check-digit validation and accept Arabic-Indic digits:

```python
from presidio_analyzer import AnalyzerEngine
from gulf_pii.presidio import add_gulf_recognizers   # pip install "gulf-pii-scanner[presidio]"

analyzer = AnalyzerEngine()
add_gulf_recognizers(analyzer.registry)
analyzer.analyze("Iqama 2345678904, Emirates ID 784-1990-1234567-6", language="en")
# SA_IQAMA 0.65 (raised by the word "Iqama"), AE_EMIRATES_ID 1.0
```

Entity names (`SA_NATIONAL_ID`, `SA_IQAMA`, `AE_EMIRATES_ID`) match the recognizers proposed upstream in [presidio#2588](https://github.com/data-privacy-stack/presidio/pull/2588), so switching to the built-in ones later needs no change to your anonymizer settings.

## Use it in Python

```python
from gulf_pii import detect, is_saudi_national_id, scan_csv, to_markdown

detect("SA03 8000 0000 6080 1016 7519")   # 'saudi_iban'
is_saudi_national_id("١٠٨٧٦٥٤٣٢١")         # Arabic-Indic digits are fine

findings = scan_csv("customers.csv", max_rows=5000)
print(to_markdown(findings))
personal_columns = [f.column for f in findings if f.is_personal]
```

`scan_rows(header, rows)` works with any iterator of rows, so you can feed it a database cursor or a pandas `itertuples()` sample.

## Where it fits

1. **Before a data migration or lakehouse load:** find the columns that need masking or restricted access.
2. **Before an LLM or RAG project:** make sure national IDs and IBANs don't end up in prompts, embeddings or logs.
3. **During data classification:** give your data governance team a first, evidence-based list of personal-data columns to review.

This tool finds candidates; it does not decide your classification. The final call on how each dataset is classified and protected belongs to your data management office under PDPL and the NDMO standards.

## Roadmap

- [ ] Qatar, Kuwait, Bahrain and Oman national ID formats
- [ ] Saudi Commercial Registration (CR) and VAT numbers
- [x] Parquet and TSV files
- [x] Pre-commit hook and GitHub Action that block commits containing validated IDs
- [x] Microsoft Presidio recognizers for free text
- [ ] Database connectors
- [ ] Arabic person-name detection from values, not just column names
- [x] Saudi and UAE ID validation proposed upstream to Microsoft Presidio ([data-privacy-stack/presidio#2588](https://github.com/data-privacy-stack/presidio/pull/2588)), so teams already using Presidio can detect them in free text

Contributions are welcome, especially ID formats from other GCC countries. Please include a test with a synthetic, valid example. **Never commit real personal data.**

## Related work

- [Microsoft Presidio](https://github.com/data-privacy-stack/presidio): the open-source PII detection framework. Use Presidio for free text and documents; use this tool to profile table columns. The Saudi National ID, Iqama and Emirates ID recognizers are proposed there in [#2588](https://github.com/data-privacy-stack/presidio/pull/2588).

- [Gulf Text-to-SQL Bench](https://github.com/usmanbilytica/arabic-text-to-sql-bench): does an LLM still write correct SQL when the question is asked in Gulf dialect?
- [Awesome GCC Data & AI](https://github.com/usmanbilytica/awesome-gcc-data-ai): open data, NDMO and PDPL rules, Arabic LLMs and tools for the region.

## Author

Built by [Usman Ahmad](https://github.com/usmanbilytica), Co-Founder & Global CEO of [Bilytica](https://bilytica.sa), a Riyadh data and AI company. MIT licensed.
