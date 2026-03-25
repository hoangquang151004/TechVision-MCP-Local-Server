from mcp.types import Tool, TextContent
from src.database.mysql import get_mysql_connection
from src.database.postgres import get_postgres_connection

DATABASE_TOOLS_DEF = [
    Tool(
        name="mysql_list_databases",
        description="Lấy danh sách các database khả dụng trên MySQL",
        inputSchema={"type": "object", "properties": {}, "required": []}
    ),
    Tool(
        name="mysql_list_tables",
        description="Lấy danh sách các bảng (tables) trong một database cụ thể trên MySQL.",
        inputSchema={"type": "object", "properties": {"database": {"type": "string", "description": "Tên cơ sở dữ liệu"}}, "required": ["database"]}
    ),
    Tool(
        name="mysql_execute_query",
        description="Thực thi một câu lệnh SQL trên MySQL database.",
        inputSchema={
            "type": "object",
            "properties": {
                "database": {"type": "string", "description": "Tên cơ sở dữ liệu"},
                "query": {"type": "string", "description": "Câu lệnh SQL cần thực thi"}
            },
            "required": ["database", "query"]
        }
    ),
    Tool(
        name="postgres_execute_query",
        description="Thực thi một câu lệnh SQL trên PostgreSQL database.",
        inputSchema={"type": "object", "properties": {"query": {"type": "string", "description": "Câu lệnh SQL cần thực thi"}}, "required": ["query"]}
    )
]

def execute_mysql_list_databases(args: dict):
    conn = None
    try:
        conn = get_mysql_connection()
        with conn.cursor() as cursor:
            cursor.execute("SHOW DATABASES;")
            databases = [row[0] for row in cursor.fetchall()]
            result = "Danh sách databases:\n- " + "\n- ".join(databases)
            return [TextContent(type="text", text=result)]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi mysql_list_databases: {e}")]
    finally:
        if conn: conn.close()

def execute_mysql_list_tables(args: dict):
    db = args.get("database")
    conn = None
    try:
        conn = get_mysql_connection(db)
        with conn.cursor() as cursor:
            cursor.execute("SHOW TABLES;")
            tables = [row[0] for row in cursor.fetchall()]
            if not tables:
                return [TextContent(type="text", text=f"Không có bảng nào trong database '{db}'.")]
            result = f"Danh sách bảng trong '{db}':\n- " + "\n- ".join(tables)
            return [TextContent(type="text", text=result)]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi mysql_list_tables: {e}")]
    finally:
        if conn: conn.close()

def execute_mysql_query(args: dict):
    db = args.get("database")
    query = args.get("query")
    conn = None
    try:
        conn = get_mysql_connection(db)
        with conn.cursor() as cursor:
            cursor.execute(query)
            if query.strip().upper().startswith(("SELECT", "SHOW", "DESCRIBE")):
                columns = [desc[0] for desc in cursor.description]
                rows = cursor.fetchall()
                if not rows:
                    return [TextContent(type="text", text="Truy vấn thành công nhưng không có kết quả nào được trả về.")]
                
                result = f"Columns: {', '.join(columns)}\n"
                result += "-" * 50 + "\n"
                for row in rows[:50]:
                    result += str(row) + "\n"
                if len(rows) > 50:
                    result += f"...(Hiển thị 50 / {len(rows)} dòng)"
                return [TextContent(type="text", text=result)]
            else:
                conn.commit()
                return [TextContent(type="text", text=f"Thực thi thành công. Đã thay đổi {cursor.rowcount} dòng.")]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi mysql_execute_query: {e}")]
    finally:
        if conn: conn.close()

def execute_postgres_query(args: dict):
    query = args.get("query")
    conn = None
    try:
        conn = get_postgres_connection()
        with conn.cursor() as cursor:
            cursor.execute(query)
            if query.strip().upper().startswith(("SELECT", "SHOW", "WITH", "DESCRIBE")):
                columns = [desc[0] for desc in cursor.description]
                rows = cursor.fetchall()
                if not rows:
                    return [TextContent(type="text", text="Truy vấn thành công nhưng không có kết quả nào được trả về.")]
                
                result = f"Columns: {', '.join(columns)}\n"
                result += "-" * 50 + "\n"
                for row in rows[:50]:
                    result += str(row) + "\n"
                if len(rows) > 50:
                    result += f"...(Hiển thị 50 / {len(rows)} dòng)"
                return [TextContent(type="text", text=result)]
            else:
                conn.commit()
                return [TextContent(type="text", text=f"Thực thi thành công. Đã thay đổi {cursor.rowcount} dòng.")]
    except Exception as e:
        return [TextContent(type="text", text=f"Lỗi postgres_execute_query: {e}")]
    finally:
        if conn: conn.close()

# Function Dispatch Mapping
DATABASE_HANDLERS = {
    "mysql_list_databases": execute_mysql_list_databases,
    "mysql_list_tables": execute_mysql_list_tables,
    "mysql_execute_query": execute_mysql_query,
    "postgres_execute_query": execute_postgres_query
}
