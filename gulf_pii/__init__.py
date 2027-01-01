"""gulf-pii-scanner: find Saudi and UAE personal data in tabular files."""

from .scanner import ColumnFinding, mask, scan_csv, scan_file, scan_parquet, scan_rows, to_json, to_markdown
from .validators import (
    detect,
    iban_valid,
    is_email,
    is_qatar_id,
    is_saudi_iban,
    is_saudi_iqama,
    is_saudi_mobile,
    is_saudi_national_id,
    is_uae_emirates_id,
    is_uae_iban,
    is_uae_mobile,
    normalize_digits,
)

__version__ = "0.3.0"
