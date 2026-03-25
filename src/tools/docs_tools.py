import os
import re
from mcp.types import Tool, TextContent

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ALLOWED_DOCS_DIR = os.path.realpath(os.path.join(_BASE_DIR, "docs"))

def _validate_path(file_path: str):
    if not file_path.lower().endswith('.md'):
        raise ValueError("Chỉ cho phép thao tác trên các file .md")
        
    real_path = os.path.realpath(file_path)
    
    if not real_path.startswith(ALLOWED_DOCS_DIR):
        raise ValueError(f"Vi phạm bảo mật: Đường dẫn {file_path} nằm ngoài thư mục cho phép ./docs")
        
    return real_path

DOCS_TOOLS_DEF = [
    Tool(
        name="write_md_file",
        description="Tạo mới, ghi đè hoặc viết tiếp vào file markdown (.md) trong thư mục ./docs.",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Đường dẫn file .md"},
                "content": {"type": "string", "description": "Nội dung cần ghi"},
                "mode": {"type": "string", "enum": ["write", "append"], "description": "Chế độ ghi ('write' để ghi đè, 'append' để viết tiếp)"}
            },
            "required": ["file_path", "content", "mode"]
        }
    ),
    Tool(
        name="update_markdown_section",
        description="Cập nhật một section cụ thể trong file markdown dựa vào heading.",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Đường dẫn file .md"},
                "heading": {"type": "string", "description": "Tên heading cần cập nhật (ví dụ: 'Tiêu đề cần cập nhật')"},
                "new_content": {"type": "string", "description": "Nội dung mới sẽ thay thế cho section đó"}
            },
            "required": ["file_path", "heading", "new_content"]
        }
    )
]

def execute_write_md_file(args: dict):
    file_path = args.get("file_path")
    content = args.get("content")
    mode = args.get("mode")
    
    try:
        real_path = _validate_path(file_path)
        os.makedirs(os.path.dirname(real_path), exist_ok=True)
        
        file_mode = 'a' if mode == 'append' else 'w'
        with open(real_path, file_mode, encoding='utf-8') as f:
            f.write(content)
            
        action = "Viết tiếp vào" if mode == 'append' else "Ghi đè/Tạo mới"
        return [TextContent(type="text", text=f"Thành công: {action} file {file_path}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi write_md_file: {e}")]

def execute_update_markdown_section(args: dict):
    file_path = args.get("file_path")
    heading = args.get("heading")
    new_content = args.get("new_content")
    
    try:
        real_path = _validate_path(file_path)
        
        if not os.path.exists(real_path):
            raise FileNotFoundError(f"File {file_path} chưa tồn tại. Vui lòng dùng write_md_file trước.")
            
        with open(real_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        pattern = rf"(##+ {re.escape(heading)}\n)(.*?)(?=\n##+ |\Z)"
        
        match = re.search(pattern, content, flags=re.DOTALL)
        if not match:
            raise ValueError(f"Không tìm thấy heading '{heading}' trong file {file_path}")
            
        def repl(m):
            return f"{m.group(1)}{new_content}"
            
        new_file_content = re.sub(pattern, repl, content, flags=re.DOTALL)
        
        with open(real_path, 'w', encoding='utf-8') as f:
            f.write(new_file_content)
            
        return [TextContent(type="text", text=f"Thành công: Đã cập nhật section '{heading}' trong {file_path}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi update_markdown_section: {e}")]

DOCS_HANDLERS = {
    "write_md_file": execute_write_md_file,
    "update_markdown_section": execute_update_markdown_section
}
