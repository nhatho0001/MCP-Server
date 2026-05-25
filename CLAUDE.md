# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

All commands assume the venv is activated: `.\.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (macOS/Linux).

```bash
# Run MCP server (stdio — used by MCP clients)
python src/server.py

# Run all tests
pytest tests/ -v

# Run a single test
pytest tests/test_tools/test_readers.py::test_csv_reader -v

# Generate sample data files into sample_data/
python scripts/generate_sample_data.py

# Lint
ruff check src/

# Format
ruff format src/

# Type check
mypy src/

# Inspect MCP tools interactively
npx @modelcontextprotocol/inspector python src/server.py
```

## Architecture

### Two execution paths for the same tools

The project has two consumers of the reader tools:

1. **Direct MCP tool calls** — `src/server.py` handles `call_tool()` requests from MCP clients. Each tool name maps directly to a reader or operation.

2. **AI agent loop** — `src/agent/data_agent.py` runs an Ollama-powered agentic loop. The `ask_agent` MCP tool triggers this: the agent receives a natural-language question, decides which tools to call, executes them via `_dispatch_tool()`, and feeds results back into the conversation until Ollama stops requesting tool calls.

Both paths use identical reader classes (`src/tools/`) and formatter utilities (`src/utils/`), but the tool definitions are duplicated — `TOOL_DEFINITIONS` in `data_agent.py` (for Ollama's function-calling API) mirrors the `Tool(...)` objects in `server.py` (for MCP clients).

### Reader contract

Every reader (`CsvReader`, `ExcelReader`, `JsonReader`, `ParquetReader`) inherits `BaseReader` and returns a `(pd.DataFrame, DataResult)` tuple. `DataResult` is a Pydantic model holding schema, preview rows, and row/col counts. `MAX_FILE_SIZE_MB` and `MAX_ROWS_PREVIEW` are read from env at import time in `base_reader.py`.

Format auto-detection by extension is implemented independently in two places: `data_synthesizer._load_auto()` and `data_agent._load_auto_df()`. If you add a new format, update both.

### Adding a new tool

1. Add the reader in `src/tools/<format>_reader.py` inheriting `BaseReader`.
2. Register it in `src/server.py` under both `list_tools()` and `call_tool()`.
3. Add the same function definition to `TOOL_DEFINITIONS` in `src/agent/data_agent.py` and handle it in `_dispatch_tool()`.
4. Update the two `_load_auto*` helpers if the new format should be usable by `query_data`, `summarize_data`, and `synthesize_datasets`.

## Environment

Copy `.env.example` to `.env` before running. Key variables:

| Variable | Default | Notes |
|---|---|---|
| `OLLAMA_MODEL` | `llama3.2` | Must support tool/function calling |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `MAX_FILE_SIZE_MB` | `100` | Read at module import time |
| `MAX_ROWS_PREVIEW` | `50` | Read at module import time |

`MAX_FILE_SIZE_MB` and `MAX_ROWS_PREVIEW` are evaluated once when `base_reader.py` is first imported, so changing them at runtime has no effect.

## Known issues / caveats

- `DataResult` has a field named `schema` which shadows `BaseModel.schema` — a Pydantic v2 warning appears in tests. Renaming the field to `columns_schema` would fix it.
- `query_data`, `summarize_data`, and `export_result` in `server.py` contain duplicated extension-dispatch logic (same pattern repeated three times). The `_load_auto_df` helper in `data_agent.py` is the canonical version but is not shared with `server.py`.
- Tests require the venv and `tabulate` to be installed (`pip install tabulate`) for `DataFrame.to_markdown()` to work.
