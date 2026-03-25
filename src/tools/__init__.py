from mcp.types import Tool, TextContent
from src.core.mcp_server import app
from src.tools.system_tools import SYSTEM_TOOLS_DEF, SYSTEM_HANDLERS
from src.tools.database_tools import DATABASE_TOOLS_DEF, DATABASE_HANDLERS
from src.tools.docs_tools import DOCS_TOOLS_DEF, DOCS_HANDLERS
from src.tools.code_analyzer_tools import CODE_ANALYZER_TOOLS_DEF, CODE_ANALYZER_HANDLERS
from src.tools.git_tools import GIT_TOOLS_DEF, GIT_HANDLERS
from src.tools.monitor_tools import MONITOR_TOOLS_DEF, MONITOR_HANDLERS

ALL_TOOLS = SYSTEM_TOOLS_DEF + DATABASE_TOOLS_DEF + DOCS_TOOLS_DEF + CODE_ANALYZER_TOOLS_DEF + GIT_TOOLS_DEF + MONITOR_TOOLS_DEF
ALL_HANDLERS = {**SYSTEM_HANDLERS, **DATABASE_HANDLERS, **DOCS_HANDLERS, **CODE_ANALYZER_HANDLERS, **GIT_HANDLERS, **MONITOR_HANDLERS}

def register_all_tools():
    @app.list_tools()
    async def list_tools() -> list[Tool]:
        return ALL_TOOLS

    @app.call_tool()
    async def call_tool(name: str, arguments: dict) -> list[TextContent]:
        handler = ALL_HANDLERS.get(name)
        if not handler:
            raise ValueError(f"Server không tìm thấy tool hoặc chưa được đăng ký: {name}")
            
        return handler(arguments)
