import pandas as pd
import pytest

from src.data import load_raw


def write_csv(path, columns, rows):
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False)


def test_load_raw_normalises_expected_columns(tmp_path):
    path = tmp_path / "sample.csv"
    columns = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate",
               "Price", "Customer ID", "Country"]
    rows = [["1", "10001", "item", 2, "2010-12-01 08:26:00", 3.5, 12345, "United Kingdom"]]
    write_csv(path, columns, rows)

    result = load_raw(path)

    assert list(result.columns) == ["invoice", "stock_code", "description", "quantity",
                                    "invoice_date", "price", "customer_id", "country"]
    assert result.loc[0, "invoice_date"] == pd.Timestamp("2010-12-01 08:26:00")


def test_load_raw_reports_missing_columns(tmp_path):
    path = tmp_path / "bad_schema.csv"
    write_csv(path, ["Invoice", "StockCode"], [["1", "10001"]])

    with pytest.raises(ValueError, match="missing required column"):
        load_raw(path)


def test_load_raw_reports_invalid_dates(tmp_path):
    path = tmp_path / "bad_dates.csv"
    columns = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate",
               "Price", "Customer ID", "Country"]
    rows = [["1", "10001", "item", 2, "not-a-date", 3.5, 12345, "United Kingdom"]]
    write_csv(path, columns, rows)

    with pytest.raises(ValueError, match="invalid InvoiceDate"):
        load_raw(path)
