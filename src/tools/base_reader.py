"""Base class for all data readers."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

import pandas as pd
from pydantic import BaseModel

MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "100"))
MAX_ROWS_PREVIEW = int(os.getenv("MAX_ROWS_PREVIEW", "50"))


class DataResult(BaseModel):
    file_path: str
    format: str
    total_rows: int
    total_cols: int
    schema: list[dict]
    preview: list[dict]
    truncated: bool


def _check_file(path: str) -> None:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File not found: {path}")
    size_mb = os.path.getsize(path) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(f"File size {size_mb:.1f} MB exceeds limit {MAX_FILE_SIZE_MB} MB")


class BaseReader(ABC):
    @abstractmethod
    def read(self, file_path: str, **kwargs) -> tuple[pd.DataFrame, DataResult]:
        """Return (full_df, DataResult with preview)."""
