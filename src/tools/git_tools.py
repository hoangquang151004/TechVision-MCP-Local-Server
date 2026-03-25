import os
import subprocess
from mcp.types import Tool, TextContent

GIT_TOOLS_DEF = [
    Tool(
        name="get_git_diff",
        description="Lấy danh sách các dòng thay đổi trong git working tree.",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Đường dẫn file cần xem diff (để trống để xem tất cả)"},
                "staged": {"type": "boolean", "description": "True nếu muốn xem thay đổi đã được staged (git diff --staged)"}
            }
        }
    ),
    Tool(
        name="get_recent_commits",
        description="Lấy lịch sử commit gần đây của dự án.",
        inputSchema={
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Số lượng commit muốn lấy (mặc định 5, tối đa 50)"},
                "file_path": {"type": "string", "description": "Đường dẫn file cụ thể để lọc lịch sử (tùy chọn)"}
            }
        }
    )
]

def _run_git(args: list, cwd: str) -> str:
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        if result.returncode != 0:
            if "not a git repository" in result.stderr.lower():
                raise ValueError(f"Thư mục {cwd} không phải là git repository. Gợi ý: chạy 'git init' trước.")
            raise ValueError(f"Git error: {result.stderr.strip()}")
        return result.stdout
    except FileNotFoundError:
        raise ValueError("Lỗi: Không tìm thấy 'git'. Vui lòng cài đặt Git và thêm vào môi trường PATH.")

def execute_get_git_diff(args: dict):
    file_path = args.get("file_path", "")
    staged = args.get("staged", False)
    
    cwd = os.getcwd()
    
    git_args = ["diff"]
    if staged:
        git_args.append("--staged")
    if file_path:
        git_args.extend(["--", file_path])
        
    try:
        diff_output = _run_git(git_args, cwd=cwd)
        
        if not diff_output.strip():
            return [TextContent(type="text", text="Không có thay đổi nào.")]
            
        lines = diff_output.splitlines()
        total_lines = len(lines)
        
        if total_lines > 200:
            display_lines = lines[:200]
            truncated = True
        else:
            display_lines = lines
            truncated = False
            
        target_name = file_path if file_path else "Toàn bộ working tree"
        output = f"Git diff — {target_name}\n"
        output += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        output += "\n".join(display_lines)
        
        if truncated:
            output += f"\n\n(Hiển thị 200 / {total_lines} dòng thay đổi)"
        else:
            output += f"\n\n(Hiển thị {total_lines} / {total_lines} dòng thay đổi)"
            
        return [TextContent(type="text", text=output)]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi get_git_diff: {e}")]

def execute_get_recent_commits(args: dict):
    limit = args.get("limit", 5)
    file_path = args.get("file_path", "")
    cwd = os.getcwd()
    
    try:
        limit = int(limit)
    except (ValueError, TypeError):
        limit = 5
    if limit > 50:
        limit = 50
        
    git_args = ["log", "--oneline", "--pretty=format:%H|%as|%an|%s", "-n", str(limit)]
    if file_path:
        git_args.extend(["--", file_path])
        
    try:
        log_output = _run_git(git_args, cwd=cwd)
        
        if not log_output.strip():
            return [TextContent(type="text", text="Dự án chưa có commit nào.")]
            
        lines = log_output.splitlines()
        
        target_name = file_path if file_path else cwd
        output = f"{len(lines)} commit gần nhất — {target_name}\n"
        output += "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        output += "#  Hash     Ngày         Tác giả   Message\n"
        output += "── ──────── ──────────── ───────── ──────────────────────────────────────\n"
        
        for idx, line in enumerate(lines, 1):
            parts = line.split("|", 3)
            if len(parts) == 4:
                hash_val, date, author, msg = parts
                output += f"{idx:<2} {hash_val[:7]:<8} {date:<12} {author[:9]:<9} {msg}\n"
                
        return [TextContent(type="text", text=output.strip())]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi get_recent_commits: {e}")]

GIT_HANDLERS = {
    "get_git_diff": execute_get_git_diff,
    "get_recent_commits": execute_get_recent_commits
}
