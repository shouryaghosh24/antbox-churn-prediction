"""Load and validate the raw UCI Online Retail II file."""
import io
import urllib.request
import zipfile

import pandas as pd

from . import config

RENAME = {
    "Invoice": "invoice", "StockCode": "stock_code", "Description": "description",
    "Quantity": "quantity", "InvoiceDate": "invoice_date", "Price": "price",
    "Customer ID": "customer_id", "Country": "country",
}
REQUIRED_COLUMNS = list(RENAME)


def _read(name, buf):
    text = {"Invoice": str, "StockCode": str}
    if name.lower().endswith(".csv"):
        return pd.read_csv(buf, dtype=text, encoding="utf-8", encoding_errors="replace")
    sheets = pd.read_excel(buf, sheet_name=None, dtype=text)
    return pd.concat(sheets.values(), ignore_index=True)


def _validate_columns(df):
    """Validate the source schema before renaming/selecting columns."""
    # Strip accidental whitespace in headers, but preserve the expected source names.
    df = df.copy()
    df.columns = [str(column).strip() for column in df.columns]

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        available = [str(column) for column in df.columns]
        raise ValueError(
            "Input dataset is missing required column(s): "
            f"{missing}. Available columns: {available}"
        )

    unexpected = [column for column in df.columns if column not in REQUIRED_COLUMNS]
    if unexpected:
        print(f"Warning: ignoring unexpected input column(s): {unexpected}")

    return df


def _parse_invoice_dates(series):
    """Parse dates and fail with a useful diagnostic if any values are invalid."""
    parsed = pd.to_datetime(series, errors="coerce")
    invalid = parsed.isna() & series.notna()
    if invalid.any():
        examples = series.loc[invalid].astype(str).drop_duplicates().head(5).tolist()
        raise ValueError(
            f"Found {int(invalid.sum())} invalid InvoiceDate value(s). "
            f"Examples: {examples}. Correct the source data before continuing."
        )
    if parsed.isna().any():
        raise ValueError(
            f"Found {int(parsed.isna().sum())} missing InvoiceDate value(s). "
            "InvoiceDate is required for chronological analysis."
        )
    return parsed


def find_raw():
    files = sorted(p for p in config.RAW_DIR.glob("*") if p.suffix.lower() in {".zip", ".csv", ".xlsx"})
    if files:
        return files[0]
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = config.RAW_DIR / "online_retail_II.zip"
    print(f"Downloading {config.DATA_URL}")
    urllib.request.urlretrieve(config.DATA_URL, target)
    return target


def load_raw(path=None):
    path = path or find_raw()
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            candidates = [n for n in z.namelist() if n.lower().endswith((".csv", ".xlsx"))]
            if not candidates:
                raise ValueError(f"No CSV or XLSX dataset found inside {path}")
            name = candidates[0]
            df = _read(name, io.BytesIO(z.read(name)))
    else:
        df = _read(path.name, path)

    df = _validate_columns(df)
    df = df.rename(columns=RENAME)[list(RENAME.values())]
    df["invoice_date"] = _parse_invoice_dates(df["invoice_date"])
    df["invoice"] = df["invoice"].astype(str).str.strip()
    df["stock_code"] = df["stock_code"].astype(str).str.strip().str.upper()
    return df
