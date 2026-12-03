"""Scan tabular data column by column and report likely personal data."""

from __future__ import annotations

import csv
import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Iterable

from .validators import detect

# Column names that suggest personal data even when the values don't validate.
_NAME_HINTS = {
    "name": "person_name", "full_name": "person_name", "first_name": "person_name",
    "last_name": "person_name", "الاسم": "person_name", "اسم": "person_name",
    "dob": "date_of_birth", "birth": "date_of_birth", "تاريخ_الميلاد": "date_of_birth",
    "address": "address", "العنوان": "address", "passport": "passport",
    "nationality": "nationality", "الجنسية": "nationality",
}


@dataclass
class ColumnFinding:
    column: str
    rows_checked: int
    detected_type: str | None
    match_rate: float
    name_hint: str | None = None
    examples_masked: list[str] = field(default_factory=list)
    all_types: list[str] = field(default_factory=list)

    @property
    def is_personal(self) -> bool:
        return (self.detected_type is not None and self.match_rate >= 0.5) or self.name_hint is not None


def mask(value: str, keep: int = 3) -> str:
    """Mask all but the last `keep` characters, e.g. 1*******34."""
    text = str(value).strip()
    if len(text) <= keep + 1:
        return "*" * len(text)
    return text[0] + "*" * (len(text) - keep - 1) + text[-keep:]


def _name_hint(column: str) -> str | None:
    key = column.strip().lower().replace(" ", "_")
    for hint, label in _NAME_HINTS.items():
        if hint in key:
            return label
    return None


def scan_rows(header: list[str], rows: Iterable[list[str]], max_rows: int = 1000) -> list[ColumnFinding]:
    counters = [Counter() for _ in header]
    examples: list[list[str]] = [[] for _ in header]
    non_empty = [0] * len(header)
    for n, row in enumerate(rows):
        if n >= max_rows:
            break
        for i, value in enumerate(row[: len(header)]):
            if value is None or str(value).strip() == "":
                continue
            non_empty[i] += 1
            kind = detect(value)
            if kind:
                counters[i][kind] += 1
                if len(examples[i]) < 3:
                    examples[i].append(mask(value))
    findings = []
    for i, column in enumerate(header):
        top = counters[i].most_common()
        kind = top[0][0] if top else None
        hits = sum(counters[i].values())
        rate = hits / non_empty[i] if non_empty[i] else 0.0
        findings.append(ColumnFinding(column, non_empty[i], kind, round(rate, 3), _name_hint(column),
                                      examples[i], [k for k, _ in top]))
    return findings


def scan_csv(path: str, max_rows: int = 1000, encoding: str = "utf-8-sig") -> list[ColumnFinding]:
    with open(path, newline="", encoding=encoding) as f:
        reader = csv.reader(f)
        header = next(reader, [])
        return scan_rows(header, reader, max_rows=max_rows)


def scan_parquet(path: str, max_rows: int = 1000) -> list[ColumnFinding]:
    """Scan the first `max_rows` rows of a Parquet file. Needs the optional `pyarrow` package."""
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise RuntimeError("Parquet support needs pyarrow: pip install 'gulf-pii-scanner[parquet]'") from exc
    parquet_file = pq.ParquetFile(path)
    header = list(parquet_file.schema_arrow.names)
    rows: list[list[str]] = []
    for batch in parquet_file.iter_batches(batch_size=min(max_rows, 1000)):
        columns = [batch.column(i).to_pylist() for i in range(batch.num_columns)]
        for values in zip(*columns):
            rows.append(["" if v is None else str(v) for v in values])
            if len(rows) >= max_rows:
                break
        if len(rows) >= max_rows:
            break
    return scan_rows(header, rows, max_rows=max_rows)


def scan_file(path: str, max_rows: int = 1000) -> list[ColumnFinding]:
    """Scan a CSV, TSV or Parquet file, chosen by its extension."""
    lower = path.lower()
    if lower.endswith(".parquet"):
        return scan_parquet(path, max_rows=max_rows)
    if lower.endswith(".tsv"):
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f, delimiter="\t")
            header = next(reader, [])
            return scan_rows(header, reader, max_rows=max_rows)
    return scan_csv(path, max_rows=max_rows)


def to_markdown(findings: list[ColumnFinding]) -> str:
    lines = ["| Column | Personal data? | Detected type | Match rate | Name hint | Masked examples |",
             "|---|---|---|---|---|---|"]
    for f in findings:
        lines.append(f"| {f.column} | {'yes' if f.is_personal else 'no'} | {', '.join(f.all_types) or '-'} | "
                     f"{f.match_rate:.0%} | {f.name_hint or '-'} | {', '.join(f.examples_masked) or '-'} |")
    return "\n".join(lines)


def to_json(findings: list[ColumnFinding]) -> str:
    return json.dumps([{**asdict(f), "is_personal": f.is_personal} for f in findings], ensure_ascii=False, indent=2)
