# TechVision MCP Local Server

Đây là một **MCP Server** (Model Context Protocol) được thiết kế đặc biệt để chạy trên máy local, đóng vai trò như một cầu nối (bridge) cấp quyền cho AI Agent (như Claude) tương tác trực tiếp với hệ thống máy tính của bạn thông qua một bộ công cụ (Tools) mạnh mẽ và an toàn.

## 🌟 Tính năng nổi bật

Dự án cung cấp 5 nhóm công cụ (Modules) giúp AI có thể đọc hiểu source code, theo dõi git, quản lý tài liệu, giám sát hệ thống và phân tích cơ sở dữ liệu:

1. **System & Database Tools (Module 0):**
   - Đọc, duyệt cấu trúc thư mục và file.
   - Trực tiếp truy vấn và khám phá cấu trúc bảng của MySQL và PostgreSQL.
2. **Smart Markdown Editor (Module 1):**
   - Cấp quyền cho AI tự động tạo, ghi đè hoặc viết tiếp vào các báo cáo, tài liệu `.md`.
   - Cơ chế bảo mật nội bộ: Chỉ cho phép chỉnh sửa tệp trong thư mục `./docs/`.
3. **Deep Code Analyzer (Module 2):**
   - `search_codebase`: Quét và grep keyword trên toàn bộ dự án để AI hiểu dòng chảy của code.
   - `get_python_structure`: Phân tích cây AST (Abstract Syntax Tree) của tệp Python để kết xuất danh sách class/function.
   - `get_dependencies`: Kiểm tra các module import của tệp `.py`, `.js`, `.ts`.
4. **Git Tracker (Module 3):**
   - Lấy lịch sử commit gọn gàng (`get_recent_commits`).
   - Đọc chi tiết các dòng diff (`get_git_diff`) để AI theo dõi sự thay đổi của mã nguồn hoặc tự viết Release Notes.
5. **Live Monitor (Module 4):**
   - `tail_docker_logs`: Đọc log trực tiếp từ Docker container và tự động highlight các dòng ERROR/CRITICAL.
   - `run_tests`: Chạy pytest với thời gian timeout, báo cáo vắn tắt số lượng test pass/fail và tự động lưu checklist.

## ⚙️ Yêu cầu hệ thống

- **Python 3.10+**
- **Git** (Yêu cầu để dùng Module 3)
- **Docker / Docker Desktop** (Yêu cầu để dùng Module 4)
- **MySQL & PostgreSQL** (Cấu hình ở `.env` nếu có)

## 🚀 Cài đặt & Khởi động

1. **Cài đặt thư viện (Virtual Environment)**
   Mở terminal tại thư mục gốc của dự án (`D:\mcp`) và chạy:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate      # Dành cho Windows
   source .venv/bin/activate   # Dành cho MacOS/Linux

   pip install mcp starlette uvicorn pymysql psycopg2 python-dotenv pytest
   ```

2. **Cấu hình biến môi trường**
   Tạo file `.env` ở thư mục gốc (tham khảo `.env.exmple`) với nội dung:

   ```env
   # MySQL config
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=your_mysql_user
   MYSQL_PASSWORD=your_mysql_password

   # PostgreSQL config
   POSTGRES_HOST=your_postgres_host
   POSTGRES_PORT=5432
   POSTGRES_DB=your_database_name
   POSTGRES_USER=your_postgres_user
   POSTGRES_PASSWORD=your_postgres_password
   ```

3. **Chạy MCP Server**

   **Cách 1: Chế độ StdIO (Dành cho Claude Desktop)**
   Lắng nghe trực tiếp qua input/output chuẩn để Claude app có thể kết nối:

   ```bash
   python server.py
   ```

   _(Để gắn vào Claude Desktop, chỉnh sửa file `claude_desktop_config.json` để map tới đường dẫn Python của bạn)._

   **Cách 2: Chế độ SSE / Web Endpoint**
   Phục vụ dưới cấu trúc HTTP cục bộ:

   ```bash
   python server.py --web
   ```

   _MCP Server sẽ host ở địa chỉ: `http://localhost:8000/sse`_

## 📁 Cấu trúc thư mục cốt lõi

```text
D:\mcp\
├── server.py                  # Entry point chính
├── .env                       # Chứa configuration của DB
├── .gitignore                 # Bỏ qua tasks, venv, pycache và file .env
├── docs\                      # Vùng an toàn hoạt động của Module 1 (Smart Markdown Editor)
├── tasks\                     # Lưu trữ tiến trình thực hiện Task của dự án
├── src\
│   ├── api\
│   │   └── routes.py          # Startlette SSE Endpoints
│   ├── core\
│   │   ├── mcp_server.py      # Khai báo object Server (Model Context Protocol) toàn cục
│   │   └── config.py          # Lấy biến môi trường từ .env
│   ├── database\              # Các hàm factory kết nối SQL nguyên gốc
│   └── tools\
│       ├── __init__.py        # Load và register TẤT CẢ các Tool có trong hệ thống
│       ├── system_tools.py    # List dir, read files ...
│       ├── database_tools.py  # Run query, list MySQL, PostgreSQL ...
│       ├── docs_tools.py      # Module 1
│       ├── code_analyzer.py   # Module 2
│       ├── git_tools.py       # Module 3
│       └── monitor_tools.py   # Module 4
```

## 🔒 Ghi chú Bảo mật

Tất cả các chức năng chỉnh sửa text/ghi file từ server do AI thực thi đều đã bị khóa chặt trong thư mục `./docs/` thông qua `os.path.realpath`. AI không được quyền ghi đè bất cứ file thực thi `.py` nào trừ khi được sự can thiệp của cấu hình nội bộ.
