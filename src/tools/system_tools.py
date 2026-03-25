import os
from mcp.types import Tool, TextContent

SYSTEM_TOOLS_DEF = [
    Tool(
        name="list_directory",
        description="Lấy danh sách các file và thư mục trong một đường dẫn (ví dụ ổ C:\\).",
        inputSchema={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Đường dẫn thư mục tuyệt đối"}},
            "required": ["path"]
        }
    ),
    Tool(
        name="read_file",
        description="Đọc nội dung text từ một file.",
        inputSchema={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Đường dẫn file tuyệt đối"}},
            "required": ["path"]
        }
    ),
    Tool(
        name="read_directory_files",
        description="Đọc nội dung của tất cả các file trong một thư mục (chỉ đọc các file text < 1MB).",
        inputSchema={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Đường dẫn thư mục tuyệt đối"}},
            "required": ["path"]
        }
    )
]

def execute_list_directory(args: dict):
    path = args.get("path")
    try:
        files = os.listdir(path)
        result = f"Danh sách nội dung trong {path}:\n" + "\n".join(files)
        return [TextContent(type="text", text=result)]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi list_directory: {e}")]

def execute_read_file(args: dict):
    path = args.get("path")
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return [TextContent(type="text", text=content)]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi read_file: {e}")]

def execute_read_directory_files(args: dict):
    path = args.get("path")
    try:
        result_texts = []
        for filename in os.listdir(path):
            filepath = os.path.join(path, filename)
            if os.path.isfile(filepath):
                if os.path.getsize(filepath) > 1024 * 1024:
                    result_texts.append(f"=== {filename} ===\n[File quá lớn > 1MB, đã bỏ qua]")
                    continue
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        result_texts.append(f"=== {filename} ===\n{content}")
                except UnicodeDecodeError:
                    result_texts.append(f"=== {filename} ===\n[Định dạng không phải text, đã bỏ qua]")
                except Exception as e:
                    result_texts.append(f"=== {filename} ===\n[Lỗi đọc file: {e}]")
        
        if not result_texts:
            return [TextContent(type="text", text=f"Thư mục {path} không có file nào đọc được.")]
        return [TextContent(type="text", text="\n\n".join(result_texts))]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi read_directory_files: {e}")]

# Function Dispatch Mapping
SYSTEM_HANDLERS = {
    "list_directory": execute_list_directory,
    "read_file": execute_read_file,
    "read_directory_files": execute_read_directory_files
}
