"""MCP server entry point — registers all data tools and the AI agent."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

load_dotenv()

from src.tools.csv_reader import CsvReader
from src.tools.excel_reader import ExcelReader
from src.tools.json_reader import JsonReader
from src.tools.parquet_reader import ParquetReader
from src.tools.data_synthesizer import synthesize
from src.agent.data_agent import run_agent
from src.utils.formatter import df_to_markdown, schema_to_text, result_to_json

SERVER_NAME = os.getenv("MCP_SERVER_NAME", "data-agent")

server = Server(SERVER_NAME)

_csv = CsvReader()
_excel = ExcelReader()
_json = JsonReader()
_parquet = ParquetReader()


def _ok(text: str) -> list[TextContent]:
    return [TextContent(type="text", text=text)]


def _err(msg: str) -> list[TextContent]:
    return [TextContent(type="text", text=f"[Error] {msg}")]


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(name="read_csv", description="Đọc file CSV", inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "encoding": {"type": "string"},
                "separator": {"type": "string"},
            },
            "required": ["file_path"],
        }),
        Tool(name="read_excel", description="Đọc file Excel (.xlsx/.xls)", inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "sheet_name": {"type": "string"},
                "header_row": {"type": "integer"},
            },
            "required": ["file_path"],
        }),
        Tool(name="read_json", description="Đọc file JSON / JSONL", inputSchema={
            "type": "object",
            "properties": {"file_path": {"type": "string"}},
            "required": ["file_path"],
        }),
        Tool(name="read_parquet", description="Đọc file Parquet", inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "columns": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["file_path"],
        }),
        Tool(name="query_data", description="Lọc dữ liệu bằng Pandas query expression", inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "query_expr": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["file_path", "query_expr"],
        }),
        Tool(name="summarize_data", description="Thống kê mô tả dữ liệu", inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "columns": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["file_path"],
        }),
        Tool(name="synthesize_datasets", description="Merge nhiều file theo key", inputSchema={
            "type": "object",
            "properties": {
                "file_paths": {"type": "array", "items": {"type": "string"}},
                "join_key": {"type": "string"},
                "join_type": {"type": "string", "enum": ["inner", "left", "right", "outer"]},
            },
            "required": ["file_paths", "join_key"],
        }),
        Tool(name="export_result", description="Xuất DataFrame ra CSV/Excel/JSON", inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "output_path": {"type": "string"},
                "format": {"type": "string", "enum": ["csv", "excel", "json"]},
            },
            "required": ["file_path", "output_path", "format"],
        }),
        Tool(name="ask_agent", description="Gửi câu hỏi tự nhiên cho AI agent phân tích dữ liệu", inputSchema={
            "type": "object",
            "properties": {"message": {"type": "string"}},
            "required": ["message"],
        }),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    try:
        if name == "read_csv":
            df, result = _csv.read(**arguments)
            text = f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows total):**\n{df_to_markdown(df)}"
            return _ok(text)

        if name == "read_excel":
            df, result = _excel.read(**arguments)
            text = f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows total):**\n{df_to_markdown(df)}"
            return _ok(text)

        if name == "read_json":
            df, result = _json.read(**arguments)
            text = f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows total):**\n{df_to_markdown(df)}"
            return _ok(text)

        if name == "read_parquet":
            df, result = _parquet.read(**arguments)
            text = f"**Schema:**\n{schema_to_text(result.schema)}\n\n**Preview ({result.total_rows} rows total):**\n{df_to_markdown(df)}"
            return _ok(text)

        if name == "query_data":
            import os as _os
            file_path = arguments["file_path"]
            ext = _os.path.splitext(file_path)[1].lower()
            if ext == ".csv":
                df, _ = _csv.read(file_path)
            elif ext in (".xlsx", ".xls"):
                df, _ = _excel.read(file_path)
            elif ext == ".json":
                df, _ = _json.read(file_path)
            else:
                df, _ = _parquet.read(file_path)
            limit = arguments.get("limit", 50)
            filtered = df.query(arguments["query_expr"]).head(limit)
            return _ok(f"**Kết quả** ({len(filtered)} rows):\n{df_to_markdown(filtered)}")

        if name == "summarize_data":
            import os as _os
            file_path = arguments["file_path"]
            ext = _os.path.splitext(file_path)[1].lower()
            if ext == ".csv":
                df, _ = _csv.read(file_path)
            elif ext in (".xlsx", ".xls"):
                df, _ = _excel.read(file_path)
            elif ext == ".json":
                df, _ = _json.read(file_path)
            else:
                df, _ = _parquet.read(file_path)
            cols = arguments.get("columns")
            target = df[cols] if cols else df
            desc = target.describe(include="all").to_markdown()
            nulls = target.isna().sum().to_markdown()
            return _ok(f"**Describe:**\n{desc}\n\n**Null counts:**\n{nulls}")

        if name == "synthesize_datasets":
            result = synthesize(
                file_paths=arguments["file_paths"],
                join_key=arguments["join_key"],
                join_type=arguments.get("join_type", "inner"),
            )
            import pandas as pd
            preview_df = pd.DataFrame(result["preview"])
            text = (
                f"**Merged schema:**\n{schema_to_text(result['schema'])}\n\n"
                f"**Preview ({result['total_rows']} rows):**\n{df_to_markdown(preview_df)}"
            )
            return _ok(text)

        if name == "export_result":
            import os as _os
            file_path = arguments["file_path"]
            output_path = arguments["output_path"]
            fmt = arguments["format"]
            ext = _os.path.splitext(file_path)[1].lower()
            if ext == ".csv":
                df, _ = _csv.read(file_path)
            elif ext in (".xlsx", ".xls"):
                df, _ = _excel.read(file_path)
            elif ext == ".json":
                df, _ = _json.read(file_path)
            else:
                df, _ = _parquet.read(file_path)
            if fmt == "csv":
                df.to_csv(output_path, index=False)
            elif fmt == "excel":
                df.to_excel(output_path, index=False)
            elif fmt == "json":
                df.to_json(output_path, orient="records", force_ascii=False, indent=2)
            return _ok(f"Đã xuất {len(df)} rows ra `{output_path}`")

        if name == "ask_agent":
            answer = run_agent(arguments["message"])
            return _ok(answer)

        return _err(f"Unknown tool: {name}")

    except Exception as e:
        return _err(str(e))


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
