import os
import re
import subprocess
import datetime
from mcp.types import Tool, TextContent

DEFAULT_LOG_LINES = 50
MAX_LOG_LINES = 500
TEST_TIMEOUT_SECONDS = 120

MONITOR_TOOLS_DEF = [
    Tool(
        name="tail_docker_logs",
        description="Lấy log mới nhất từ một Docker container.",
        inputSchema={
            "type": "object",
            "properties": {
                "container_name": {"type": "string", "description": "Tên hoặc ID của container"},
                "lines": {"type": "integer", "description": "Số dòng log cần lấy (mặc định 50, tối đa 500)"}
            },
            "required": ["container_name"]
        }
    ),
    Tool(
        name="run_tests",
        description="Chạy pytest trên thư mục chỉ định và trả về kết quả tóm tắt. (Tự động cập nhật PROGRESS).",
        inputSchema={
            "type": "object",
            "properties": {
                "test_directory": {"type": "string", "description": "Đường dẫn thư mục chứa test"},
                "verbose": {"type": "boolean", "description": "Chạy với cờ -v"}
            },
            "required": ["test_directory"]
        }
    )
]

def execute_tail_docker_logs(args: dict):
    container_name = args.get("container_name", "")
    lines = args.get("lines", DEFAULT_LOG_LINES)
    
    try:
        lines = int(lines)
    except (ValueError, TypeError):
        lines = DEFAULT_LOG_LINES
        
    if lines > MAX_LOG_LINES:
        lines = MAX_LOG_LINES
        
    try:
        result = subprocess.run(
            ["docker", "logs", "--tail", str(lines), container_name],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        if result.returncode != 0:
            if "error during connect" in result.stderr.lower() or "daemon is not running" in result.stderr.lower():
                raise ValueError("Docker không chạy. Vui lòng khởi động Docker Desktop.")
            if "no such container" in result.stderr.lower():
                ps_res = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True, encoding='utf-8', errors='replace')
                running = ps_res.stdout.strip().replace("\n", ", ")
                raise ValueError(f"Container '{container_name}' không tồn tại. Đang chạy: [{running}]")
            raise ValueError(f"Lỗi Docker: {result.stderr.strip()}")
            
        logs = result.stdout + result.stderr
        
        error_count = 0
        highlighted_logs = []
        for line in logs.splitlines():
            if re.search(r'(ERROR|CRITICAL|Exception|Traceback)', line, re.IGNORECASE):
                error_count += 1
                
            highlighted_logs.append(line)
                
        now = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        output = f"Docker logs — container: {container_name}\n"
        output += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        output += f"Lấy lúc: {now} | {lines} dòng gần nhất\n\n"
        output += "\n".join(highlighted_logs)
        output += "\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        output += f"Tóm tắt: {error_count} dòng ERROR / CRITICAL / Exception tìm thấy"
        
        return [TextContent(type="text", text=output)]
    except FileNotFoundError:
        return [TextContent(type="text", text="Lỗi: Không tìm thấy lệnh 'docker'. Vui lòng cài đặt và đưa Docker vào PATH.")]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi tail_docker_logs: {e}")]

def _update_bonus_workflow(passed: bool, summary_text: str, failures: list):
    try:
        progress_path = os.path.realpath("./PROGRESS.md")
        if not os.path.exists(progress_path):
            return " (Không tìm thấy PROGRESS.md để cập nhật)"
            
        with open(progress_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        now = datetime.datetime.now().strftime("%d/%m/%Y")
            
        if passed:
            if "- [ ] Kiểm thử tích hợp: chạy test → tự động tick `[x]`" in content:
                content = content.replace("- [ ] Kiểm thử tích hợp: chạy test → tự động tick `[x]`", 
                                          "- [x] Kiểm thử tích hợp: chạy test → tự động tick `[x]`")
        else:
            fail_report = os.path.realpath("./docs/test_failures.md")
            os.makedirs(os.path.dirname(fail_report), exist_ok=True)
            with open(fail_report, 'a', encoding='utf-8') as f:
                f.write(f"\n## Lỗi Test ngày {now}\n\n")
                f.write("\n".join(failures) + "\n\n")
            
        log_entry = f"\n| {now} | Live Monitor | Chạy test suite: {'PASSED' if passed else 'FAILED'} |"
        if "Nhật ký thay đổi" in content:
            content = content.replace("|---|---|---|", "|---|---|---|" + log_entry)
            
        with open(progress_path, 'w', encoding='utf-8') as f:
            f.write(content)
                
        return " (PROGRESS.md đã được cập nhật tự động)"
    except Exception as e:
        return f" (Lỗi cập nhật PROGRESS.md: {e})"

def execute_run_tests(args: dict):
    test_directory = args.get("test_directory", "")
    verbose = args.get("verbose", False)
    
    if not os.path.isdir(test_directory):
        return [TextContent(type="text", text=f"Lỗi: Thư mục test '{test_directory}' không tồn tại.")]
    
    venv_pytest = os.path.join(".venv", "Scripts", "pytest.exe")
    pytest_exe = venv_pytest if os.path.exists(venv_pytest) else "pytest"
        
    cmd = [pytest_exe, test_directory, "--tb=short", "--no-header"]
    if verbose:
        cmd.insert(1, "-v")
        
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=TEST_TIMEOUT_SECONDS
        )
        
        output_lines = result.stdout.splitlines()
        passed = result.returncode == 0
        
        summary_line = ""
        failures = []
        for line in reversed(output_lines):
            if " passed" in line or " failed" in line or " error" in line:
                summary_line = line.strip()
                break
                
        if not summary_line:
            summary_line = "Không rõ kết quả (lỗi parse)"
            
        in_failures = False
        for line in output_lines:
            if line.startswith("FAILED ") or line.startswith("ERROR "):
                failures.append(line)
            if "FAILURES" in line or "ERRORS" in line:
                in_failures = True
            elif in_failures and line.startswith("="):
                in_failures = False
            elif in_failures and (line.startswith("E ") or line.startswith("> ") or line.startswith("_ ")):
                failures.append("    " + line.strip())
                
        passed_count = len(re.findall(r'(\d+) passed', summary_line)) > 0 and int(re.findall(r'(\d+) passed', summary_line)[0]) or 0
        failed_count = len(re.findall(r'(\d+) failed', summary_line)) > 0 and int(re.findall(r'(\d+) failed', summary_line)[0]) or 0
        error_count = len(re.findall(r'(\d+) error', summary_line)) > 0 and int(re.findall(r'(\d+) error', summary_line)[0]) or 0
        skipped_count = len(re.findall(r'(\d+) skipped', summary_line)) > 0 and int(re.findall(r'(\d+) skipped', summary_line)[0]) or 0
        
        status_icon = "✅ PASSED" if passed else "❌ FAILED"
        
        out = f"Kết quả pytest — {test_directory}\n"
        out += "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        out += f"{status_icon}  {summary_line}\n\n"
        out += f"  passed:  {passed_count}\n"
        out += f"  failed:  {failed_count}\n"
        out += f"  errors:  {error_count}\n"
        out += f"  skipped: {skipped_count}\n\n"
        
        if failures:
            out += "Test bị lỗi:\n"
            for f in failures[:15]: 
                out += f"  {f}\n"
            if len(failures) > 15:
                out += "  ... (xem chi tiết trong log pytest)\n\n"
                
        bonus_msg = _update_bonus_workflow(passed, summary_line, failures)
        
        if passed:
            out += f"\nTất cả test đã pass.{bonus_msg}"
        else:
            out += f"\nCó test bị fail.{bonus_msg}"
            
        return [TextContent(type="text", text=out.strip())]
    except FileNotFoundError:
        return [TextContent(type="text", text="Lỗi: Không tìm thấy 'pytest'. Vui lòng kiểm tra môi trường.")]
    except subprocess.TimeoutExpired:
        return [TextContent(type="text", text=f"Lỗi: Quá thời gian timeout {TEST_TIMEOUT_SECONDS}s. Đã tự động dừng.")]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi run_tests: {e}")]

MONITOR_HANDLERS = {
    "tail_docker_logs": execute_tail_docker_logs,
    "run_tests": execute_run_tests
}
