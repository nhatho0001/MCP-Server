"""Format DataFrames and schema dicts into readable text for MCP responses."""

from __future__ import annotations

import json

import pandas as pd


def df_to_markdown(df: pd.DataFrame, max_rows: int = 50) -> str:
    return df.head(max_rows).to_markdown(index=False)


def schema_to_text(schema: list[dict]) -> str:
    lines = ["| Column | Type | Nulls | Unique | Sample |", "|---|---|---|---|---|"]
    for s in schema:
        sample = ", ".join(str(v) for v in s["sample_values"])
        lines.append(
            f"| {s['column']} | {s['dtype']} | {s['null_count']} "
            f"| {s['unique_count']} | {sample} |"
        )
    return "\n".join(lines)


def result_to_json(data: dict | list) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)
