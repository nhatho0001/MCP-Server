from __future__ import annotations

import pandas as pd

from src.tools.base_reader import BaseReader, DataResult, MAX_ROWS_PREVIEW, _check_file
from src.utils.schema_detector import detect_schema


class CsvReader(BaseReader):
    def read(
        self,
        file_path: str,
        encoding: str = "utf-8",
        separator: str = ",",
        **kwargs,
    ) -> tuple[pd.DataFrame, DataResult]:
        _check_file(file_path)
        df = pd.read_csv(file_path, encoding=encoding, sep=separator)
        schema = detect_schema(df)
        preview = df.head(MAX_ROWS_PREVIEW).to_dict(orient="records")
        return df, DataResult(
            file_path=file_path,
            format="csv",
            total_rows=len(df),
            total_cols=len(df.columns),
            schema=schema,
            preview=preview,
            truncated=len(df) > MAX_ROWS_PREVIEW,
        )
