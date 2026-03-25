import os
import re
import ast
from mcp.types import Tool, TextContent

MAX_SEARCH_RESULTS = 100

CODE_ANALYZER_TOOLS_DEF = [
    Tool(
        name="search_codebase",
        description="Tìm kiếm keyword trong toàn bộ codebase (grep text). Bỏ qua các thư mục không cần thiết.",
        inputSchema={
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "Từ khóa cần tìm kiếm"},
                "path_to_search": {"type": "string", "description": "Thư mục gốc để tìm (ví dụ: D:\\mcp\\src)"}
            },
            "required": ["keyword", "path_to_search"]
        }
    ),
    Tool(
        name="get_python_structure",
        description="Phân tích cấu trúc file Python (.py), trích xuất danh sách class và function.",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Đường dẫn tuyệt đối đến file .py"}
            },
            "required": ["file_path"]
        }
    ),
    Tool(
        name="get_dependencies",
        description="Trích xuất các dependencies/imports từ file code (.py, .js, .ts).",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Đường dẫn tuyệt đối đến file code"}
            },
            "required": ["file_path"]
        }
    )
]

def execute_search_codebase(args: dict):
    keyword = args.get("keyword", "")
    path_to_search = args.get("path_to_search", "")
    
    if not os.path.isdir(path_to_search):
        return [TextContent(type="text", text=f"Lỗi: Thư mục {path_to_search} không tồn tại.")]
        
    allowed_exts = {".py", ".js", ".ts", ".json", ".yaml", ".yml", ".md", ".txt", ".env"}
    ignore_dirs = {".venv", "__pycache__", ".git", "node_modules"}
    
    results = []
    keyword_lower = keyword.lower()
    total_found = 0
    
    for root, dirs, files in os.walk(path_to_search):
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext not in allowed_exts:
                continue
                
            file_path = os.path.join(root, file)
            # Skip if > 1MB
            try:
                if os.path.getsize(file_path) > 1024 * 1024:
                    continue
            except OSError:
                continue
                
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    for line_num, line in enumerate(f, 1):
                        if keyword_lower in line.lower():
                            total_found += 1
                            if len(results) < MAX_SEARCH_RESULTS:
                                rel_path = os.path.relpath(file_path, path_to_search)
                                results.append(f"{rel_path}:{line_num}: {line.strip()}")
            except (UnicodeDecodeError, IOError):
                pass
                
    if not results:
        return [TextContent(type="text", text=f"Không tìm thấy keyword '{keyword}' trong {path_to_search}")]
        
    output = f"Tìm kiếm '{keyword}' trong {path_to_search} — {total_found} kết quả:\n\n"
    output += "\n".join(results)
    if total_found > MAX_SEARCH_RESULTS:
        output += f"\n\n(Hiển thị {MAX_SEARCH_RESULTS} / {total_found} kết quả)"
    else:
        output += f"\n\n(Hiển thị {total_found} / {total_found} kết quả)"
        
    return [TextContent(type="text", text=output)]

def execute_get_python_structure(args: dict):
    file_path = args.get("file_path", "")
    
    if not os.path.exists(file_path) or not file_path.endswith(".py"):
        return [TextContent(type="text", text=f"Lỗi: File {file_path} không tồn tại hoặc không phải là file .py")]
        
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        tree = ast.parse(content)
        
        classes = []
        functions = []
        variables = []
        
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                classes.append(f"  class {node.name}\t\t\tdòng {node.lineno}")
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        classes.append(f"    def {item.name}(...)\t\t\tdòng {item.lineno}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(f"  def {node.name}(...)\t\t\tdòng {node.lineno}")
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        variables.append(f"  {target.id}\t\t\tdòng {node.lineno}")
                        
        output = f"Cấu trúc file: {os.path.basename(file_path)}\n"
        output += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        if classes:
            output += "[Classes]\n" + "\n".join(classes) + "\n\n"
        if functions:
            output += "[Hàm độc lập]\n" + "\n".join(functions) + "\n\n"
        if variables:
            output += "[Biến toàn cục]\n" + "\n".join(variables) + "\n\n"
            
        if not (classes or functions or variables):
            output += "File trống hoặc không có cấu trúc phân cấp rõ ràng."
            
        return [TextContent(type="text", text=output.strip())]
    except SyntaxError as e:
        return [TextContent(type="text", text=f"Lỗi cấu trúc (SyntaxError) trong {file_path}: {e}")]
    except UnicodeDecodeError:
        return [TextContent(type="text", text=f"Lỗi: Không thể đọc file (UnicodeDecodeError).")]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi phân tích {file_path}: {e}")]

def execute_get_dependencies(args: dict):
    file_path = args.get("file_path", "")
    
    if not os.path.exists(file_path):
        return [TextContent(type="text", text=f"Lỗi: File {file_path} không tồn tại.")]
        
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        imports = set()
        if ext == ".py":
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.add(node.module)
        elif ext in [".js", ".ts", ".jsx", ".tsx"]:
            # Basic regex for js/ts imports
            import_matches = re.findall(r'import\s+.*?\s+from\s+[\'"](.*?)[\'"]', content)
            require_matches = re.findall(r'require\([\'"](.*?)[\'"]\)', content)
            imports.update(import_matches)
            imports.update(require_matches)
        else:
            return [TextContent(type="text", text=f"Lỗi: File extension {ext} không được hỗ trợ để quét dependencies.")]
            
        # Very rudiment grouping, just to follow standard pattern output
        stdlib_candidates = {'os', 'sys', 're', 'ast', 'json', 'typing', 'datetime', 'time', 'subprocess', 'asyncio'}
        
        stdlib = []
        local = []
        third_party = []
        
        for imp in sorted(imports):
            base_module = imp.split('.')[0]
            if base_module in stdlib_candidates:
                stdlib.append(imp)
            elif imp.startswith('src.') or imp.startswith('./') or imp.startswith('../'):
                local.append(imp)
            else:
                third_party.append(imp)
                
        output = f"Dependencies của: {os.path.basename(file_path)}\n"
        output += "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        if stdlib:
            output += "[stdlib]\n  " + ", ".join(stdlib) + "\n\n"
        if third_party:
            output += "[third-party]\n  " + "\n  ".join(third_party) + "\n\n"
        if local:
            output += "[local]\n  " + "\n  ".join(local) + "\n\n"
            
        if not imports:
            output += "Không có dependencies nào được tìm thấy."
            
        return [TextContent(type="text", text=output.strip())]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi trích xuất dependencies: {e}")]

CODE_ANALYZER_HANDLERS = {
    "search_codebase": execute_search_codebase,
    "get_python_structure": execute_get_python_structure,
    "get_dependencies": execute_get_dependencies
}
