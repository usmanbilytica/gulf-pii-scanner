"""Command line.

    gulf-pii scan data.csv [--json] [--max-rows N]
    gulf-pii check FILE [FILE ...] [--strict] [--max-rows N]

`scan` prints a column-by-column report. `check` is a guardrail for pre-commit
hooks and CI: it exits with status 1 when a file contains validated national
IDs or IBANs, so personal data is stopped before it is committed or shipped.
"""

from __future__ import annotations

import argparse
import sys

from .scanner import scan_file, to_json, to_markdown

# Identifiers that are personal data on their own: a validated value means a leak.
BLOCKING_TYPES = {"saudi_national_id", "saudi_iqama", "uae_emirates_id", "saudi_iban", "uae_iban"}
# Contact details are common in test fixtures, so they block only with --strict.
STRICT_TYPES = BLOCKING_TYPES | {"saudi_mobile", "uae_mobile", "email"}


def _scan(args: argparse.Namespace) -> int:
    findings = scan_file(args.path, max_rows=args.max_rows)
    print(to_json(findings) if args.json else to_markdown(findings))
    flagged = [f.column for f in findings if f.is_personal]
    print(f"\n{len(flagged)} of {len(findings)} columns look like personal data: {', '.join(flagged) or 'none'}",
          file=sys.stderr)
    return 0


def _check(args: argparse.Namespace) -> int:
    blocking = STRICT_TYPES if args.strict else BLOCKING_TYPES
    failed = 0
    for path in args.paths:
        try:
            findings = scan_file(path, max_rows=args.max_rows)
        except (OSError, UnicodeDecodeError, RuntimeError) as exc:
            print(f"{path}: skipped ({exc})", file=sys.stderr)
            continue
        problems = []
        for f in findings:
            hits = sorted(set(f.all_types) & blocking)
            if hits:
                examples = ", ".join(f.examples_masked)
                problems.append(f"  column '{f.column}': {', '.join(hits)} (e.g. {examples})")
        if problems:
            failed += 1
            print(f"{path}: personal data found")
            print("\n".join(problems))
    if failed:
        print(f"\n{failed} file(s) contain Saudi or UAE personal data. Remove or mask it, or use synthetic values "
              "that fail the check digit.", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gulf-pii", description="Find Saudi and UAE personal data in tabular files.")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="report column by column (CSV, TSV or Parquet)")
    scan.add_argument("path")
    scan.add_argument("--json", action="store_true", help="print JSON instead of a Markdown table")
    scan.add_argument("--max-rows", type=int, default=1000)
    scan.set_defaults(func=_scan)

    check = sub.add_parser("check", help="exit 1 if files contain validated IDs or IBANs (for pre-commit and CI)")
    check.add_argument("paths", nargs="+")
    check.add_argument("--strict", action="store_true", help="also fail on mobile numbers and emails")
    check.add_argument("--max-rows", type=int, default=1000)
    check.set_defaults(func=_check)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
