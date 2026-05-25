# MCP Data Agent

MCP server cung cấp AI agent phân tích và tổng hợp dữ liệu từ nhiều định dạng file (CSV, Excel, JSON, Parquet). Agent sử dụng Ollama (local LLM) để hiểu câu hỏi tự nhiên và tự động gọi các data tools phù hợp.

## Yêu cầu

- Python 3.11+
- [Ollama](https://ollama.com/download) đã cài và đang chạy
- Node.js (tùy chọn, để dùng MCP Inspector)

## Cài đặt

### 1. Clone và tạo virtual environment

```bash
git clone <repo-url>
cd mcp-server

# Windows
python -m venv .venv
.\.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Cài dependencies

```bash
pip install -r requirements.txt
```

### 3. Cấu hình môi trường

```bash
cp .env.example .env
```

Mở `.env` và điền các giá trị:

```env
OLLAMA_MODEL=llama3.2          # Model Ollama hỗ trợ tool-calling
OLLAMA_HOST=http://localhost:11434
MAX_FILE_SIZE_MB=100
MAX_ROWS_PREVIEW=50
```

### 4. Tải model Ollama

Model phải hỗ trợ **function/tool calling**. Các model được khuyến nghị:

```bash
ollama pull llama3.2        # 2GB — nhanh, hỗ trợ tool calling
ollama pull qwen2.5         # 4.7GB — tốt hơn với tiếng Việt
ollama pull mistral         # 4.1GB — tốt cho phân tích dữ liệu
```

Kiểm tra Ollama đang chạy:

```bash
ollama list
```

## Chạy server

### Stdio mode (dùng với MCP clients như Claude Desktop)

```bash
python src/server.py
```

### Kiểm tra với MCP Inspector (giao diện web)

```bash
npx @modelcontextprotocol/inspector python src/server.py
```

Mở trình duyệt tại `http://localhost:5173` để gọi thử các tools.

## Kết nối với Claude Desktop

Thêm vào file cấu hình Claude Desktop (`claude_desktop_config.json`):

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`  
**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "data-agent": {
      "command": "C:/path/to/mcp-server/.venv/Scripts/python.exe",
      "args": ["C:/path/to/mcp-server/src/server.py"],
      "env": {
        "OLLAMA_MODEL": "llama3.2"
      }
    }
  }
}
```

Thay `C:/path/to/mcp-server` bằng đường dẫn thực tế của project.

## Sử dụng

### Các tools có sẵn

| Tool | Mô tả |
|------|-------|
| `read_csv` | Đọc file CSV, trả về schema và preview |
| `read_excel` | Đọc file Excel (.xlsx / .xls) |
| `read_json` | Đọc file JSON hoặc JSONL |
| `read_parquet` | Đọc file Parquet |
| `query_data` | Lọc dữ liệu bằng Pandas query (vd: `age > 30`) |
| `summarize_data` | Thống kê mô tả: min, max, mean, null count |
| `synthesize_datasets` | Merge / join nhiều file theo một key chung |
| `export_result` | Xuất kết quả ra CSV / Excel / JSON |
| `ask_agent` | Gửi câu hỏi tự nhiên, AI tự chọn và gọi tools |

### Ví dụ dùng `ask_agent`

```
Phân tích file employees.csv và cho tôi biết phòng ban nào có lương trung bình cao nhất?
```

```
So sánh dữ liệu từ orders.parquet và customers.xlsx theo cột customer_id
```

## Tạo dữ liệu mẫu

```bash
python scripts/generate_sample_data.py
```

Tạo ra 4 file trong `sample_data/`:
- `employees.csv` — 20 nhân viên
- `departments.xlsx` — 5 phòng ban
- `sales.json` — 30 đơn hàng
- `orders.parquet` — 30 giao dịch

## Chạy tests

```bash
# Tất cả tests
pytest tests/ -v

# Một test cụ thể
pytest tests/test_tools/test_readers.py::test_csv_reader -v
```

## Cấu trúc project

```
mcp-server/
├── src/
│   ├── server.py              # MCP server, đăng ký tất cả tools
│   ├── agent/
│   │   ├── data_agent.py      # Ollama agentic loop
│   │   └── prompts.py         # System prompt
│   ├── tools/                 # Reader classes + data synthesizer
│   └── utils/                 # Schema detection, formatting
├── tests/
├── scripts/
│   └── generate_sample_data.py
├── sample_data/
├── .env.example
└── requirements.txt
```

## Troubleshooting

**Lỗi `ollama: connection refused`**  
→ Chạy `ollama serve` hoặc khởi động Ollama app trước khi chạy server.

**Lỗi `Tool calls not supported`**  
→ Đổi sang model hỗ trợ tool calling: `ollama pull llama3.2` rồi cập nhật `OLLAMA_MODEL` trong `.env`.

**Lỗi `File size exceeds limit`**  
→ Tăng `MAX_FILE_SIZE_MB` trong `.env`.

**Module not found khi chạy pytest**  
→ Chạy pytest từ thư mục gốc của project với venv đang active.
