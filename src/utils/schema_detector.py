"""Auto-detect column types and produce schema summary from a DataFrame."""

from __future__ import annotations

import pandas as pd


def detect_schema(df: pd.DataFrame) -> list[dict]:
    schema = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        null_count = int(df[col].isna().sum())
        unique_count = int(df[col].nunique(dropna=True))
        sample = df[col].dropna().head(3).tolist()
        schema.append(
            {
                "column": col,
                "dtype": dtype,
                "null_count": null_count,
                "unique_count": unique_count,
                "sample_values": sample,
            }
        )
    return schema
