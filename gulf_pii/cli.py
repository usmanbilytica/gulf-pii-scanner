"""Command line: gulf-pii scan data.csv [--json] [--max-rows N]"""

from __future__ import annotations

import argparse
import sys

from .scanner import scan_csv, to_json, to_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gulf-pii", description="Find Saudi and UAE personal data in CSV files.")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="scan a CSV file column by column")
    scan.add_argument("path")
    scan.add_argument("--json", action="store_true", help="print JSON instead of a Markdown table")
    scan.add_argument("--max-rows", type=int, default=1000)
    args = parser.parse_args(argv)

    findings = scan_csv(args.path, max_rows=args.max_rows)
    print(to_json(findings) if args.json else to_markdown(findings))
    flagged = [f.column for f in findings if f.is_personal]
    print(f"\n{len(flagged)} of {len(findings)} columns look like personal data: {', '.join(flagged) or 'none'}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
