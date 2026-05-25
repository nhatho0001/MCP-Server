"""AI agent orchestrator using Ollama for tool-calling loop."""

from __future__ import annotations

import json
import os

import ollama

from src.agent.prompts import SYSTEM_PROMPT
from src.tools.csv_reader import CsvReader
from src.tools.excel_reader import ExcelReader
from src.tools.json_reader import JsonReader
from src.tools.parquet_reader import ParquetReader
from src.tools.data_synthesizer import synthesize
from src.utils.formatter import df_to_markdown, schema_to_text

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

_csv = CsvReader()
_excel = ExcelReader()
_json = JsonReader()
_parquet = ParquetReader()

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "read_csv",
            "description": "Đọc file CSV, trả về schema và preview dữ liệu",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "encoding": {"type": "string", "default": "utf-8"},
                    "separator": {"type": "string", "default": ","},
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_excel",
            "description": "Đọc file Excel (.xlsx/.xls), chọn sheet",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "sheet_name": {"type": "string"},
                    "header_row": {"type": "integer", "default": 0},
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_json",
            "description": "Đọc file JSON hoặc JSONL",
            "parameters": {
                "type": "object",
                "properties": {"file_path": {"type": "string"}},
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_parquet",
            "description": "Đọc file Parquet, tùy chọn chọn cột",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "columns": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_data",
            "description": "Lọc và tính toán dữ liệu dùng Pandas query expression",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "query_expr": {"type": "string", "description": "Pandas query string, e.g. 'age > 30'"},
                    "limit": {"type": "integer", "default": 50},
                },
                "required": ["file_path", "query_expr"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "summarize_data",
            "description": "Thống kê mô tả: min, max, mean, null count",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "columns": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "synthesize_datasets",
            "description": "Merge/join nhiều file dữ liệu theo một key chung",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_paths": {"type": "array", "items": {"type": "string"}},
                    "join_key": {"type": "string"},
                    "join_type": {"type": "string", "enum": ["inner", "left", "right", "outer"], "default": "inner"},
                },
                "required": ["file_paths", "join_key"],
            },
        },
    },
]


def _dispatch_tool(name: str, args: dict) -> str:
    """Execute a tool call and return result as string."""
    try:
        if name == "read_csv":
            df, result = _csv.read(**args)
            return f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows):**\n{df_to_markdown(df)}"

        if name == "read_excel":
            df, result = _excel.read(**args)
            return f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows):**\n{df_to_markdown(df)}"

        if name == "read_json":
            df, result = _json.read(**args)
            return f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows):**\n{df_to_markdown(df)}"

        if name == "read_parquet":
            df, result = _parquet.read(**args)
            return f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows):**\n{df_to_markdown(df)}"

        if name == "query_data":
            file_path = args["file_path"]
            query_expr = args["query_expr"]
            limit = args.get("limit", 50)
            df, _ = _load_auto_df(file_path)
            filtered = df.query(query_expr).head(limit)
            return f"**Kết quả query** ({len(filtered)} rows):\n{df_to_markdown(filtered)}"

        if name == "summarize_data":
            file_path = args["file_path"]
            columns = args.get("columns")
            df, _ = _load_auto_df(file_path)
            target = df[columns] if columns else df
            desc = target.describe(include="all").to_markdown()
            nulls = target.isna().sum().to_markdown()
            return f"**Describe:**\n{desc}\n\n**Null counts:**\n{nulls}"

        if name == "synthesize_datasets":
            result = synthesize(
                file_paths=args["file_paths"],
                join_key=args["join_key"],
                join_type=args.get("join_type", "inner"),
            )
            import pandas as pd
            preview_df = pd.DataFrame(result["preview"])
            schema_text = schema_to_text(result["schema"])
            return f"**Merged schema:**\n{schema_text}\n\n**Preview ({result['total_rows']} rows):**\n{df_to_markdown(preview_df)}"

        return f"Unknown tool: {name}"
    except Exception as e:
        return f"[Tool error] {name}: {e}"


def _load_auto_df(file_path: str):
    import os as _os
    ext = _os.path.splitext(file_path)[1].lower()
    if ext == ".csv":
        return _csv.read(file_path)
    if ext in (".xlsx", ".xls"):
        return _excel.read(file_path)
    if ext == ".json":
        return _json.read(file_path)
    if ext == ".parquet":
        return _parquet.read(file_path)
    raise ValueError(f"Unsupported format: {ext}")


def run_agent(user_message: str) -> str:
    """Run the agentic loop: send message → handle tool calls → return final answer."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    while True:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=messages,
            tools=TOOL_DEFINITIONS,
        )
        msg = response.message

        if not msg.tool_calls:
            return msg.content or ""

        # Append assistant message with tool calls
        messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
            {"id": tc.function.name, "type": "function", "function": {"name": tc.function.name, "arguments": json.dumps(tc.function.arguments)}}
            for tc in msg.tool_calls
        ]})

        # Execute each tool and append results
        for tc in msg.tool_calls:
            tool_result = _dispatch_tool(tc.function.name, dict(tc.function.arguments))
            messages.append({
                "role": "tool",
                "content": tool_result,
                "name": tc.function.name,
            })
