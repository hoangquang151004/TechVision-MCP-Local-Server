import sys
import asyncio
import uvicorn
from mcp.server.stdio import stdio_server

# Khởi tạo core app 
from src.core.mcp_server import app

# Đăng ký tools
from src.tools import register_all_tools

# Tích hợp web app Starlette
from src.api.routes import create_web_app

# Execute registration
register_all_tools()

async def run_stdio():
    print("Khởi chạy MCP Server (Chế độ StdIO cho Claude Desktop)...", file=sys.stderr)
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--web":
        print("🚀 Khởi chạy MCP Server (Chế độ Website SSE) tại: http://localhost:8000/sse")
        web_app = create_web_app()
        uvicorn.run(web_app, host="0.0.0.0", port=8000)
    else:
        asyncio.run(run_stdio())
