"""Merge / join multiple DataFrames loaded from different files."""

from __future__ import annotations

import os

import pandas as pd

from src.tools.base_reader import MAX_ROWS_PREVIEW, _check_file
from src.utils.schema_detector import detect_schema


def _load_auto(file_path: str) -> pd.DataFrame:
    """Detect format by extension and load."""
    _check_file(file_path)
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".csv":
        return pd.read_csv(file_path)
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    if ext == ".json":
        try:
            return pd.read_json(file_path)
        except ValueError:
            return pd.read_json(file_path, lines=True)
    if ext == ".parquet":
        return pd.read_parquet(file_path)
    raise ValueError(f"Unsupported format: {ext}")


def synthesize(
    file_paths: list[str],
    join_key: str,
    join_type: str = "inner",
) -> dict:
    """Join multiple files on a common key."""
    dfs = [_load_auto(p) for p in file_paths]
    if not dfs:
        raise ValueError("No files provided")

    result = dfs[0]
    for df in dfs[1:]:
        result = result.merge(df, on=join_key, how=join_type, suffixes=("", "_dup"))

    schema = detect_schema(result)
    preview = result.head(MAX_ROWS_PREVIEW).to_dict(orient="records")
    return {
        "total_rows": len(result),
        "total_cols": len(result.columns),
        "schema": schema,
        "preview": preview,
        "truncated": len(result) > MAX_ROWS_PREVIEW,
    }
