"""Unit tests for data reader tools."""

import os
import pytest
import pandas as pd

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "..", "sample_data")


@pytest.fixture(scope="session", autouse=True)
def generate_samples():
    import subprocess, sys
    script = os.path.join(os.path.dirname(__file__), "..", "..", "scripts", "generate_sample_data.py")
    subprocess.run([sys.executable, script], check=True)


def test_csv_reader():
    from src.tools.csv_reader import CsvReader
    df, result = CsvReader().read(f"{SAMPLE}/employees.csv")
    assert result.total_rows == 20
    assert result.format == "csv"
    assert len(result.schema) > 0


def test_excel_reader():
    from src.tools.excel_reader import ExcelReader
    df, result = ExcelReader().read(f"{SAMPLE}/departments.xlsx")
    assert result.total_rows == 5
    assert result.format == "excel"


def test_json_reader():
    from src.tools.json_reader import JsonReader
    df, result = JsonReader().read(f"{SAMPLE}/sales.json")
    assert result.total_rows == 30
    assert result.format == "json"


def test_parquet_reader():
    from src.tools.parquet_reader import ParquetReader
    df, result = ParquetReader().read(f"{SAMPLE}/orders.parquet")
    assert result.total_rows == 30
    assert result.format == "parquet"


def test_file_not_found():
    from src.tools.csv_reader import CsvReader
    with pytest.raises(FileNotFoundError):
        CsvReader().read("nonexistent.csv")


def test_synthesize():
    from src.tools.data_synthesizer import synthesize
    result = synthesize(
        file_paths=[f"{SAMPLE}/employees.csv", f"{SAMPLE}/employees.csv"],
        join_key="id",
        join_type="inner",
    )
    assert result["total_rows"] == 20
