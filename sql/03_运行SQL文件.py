"""用 Python 连接 MySQL,执行一个 .sql 查询文件并打印结果表。

用法(在项目根目录的 PowerShell 里运行,先设置过 MYSQL_PASSWORD):
    python sql/03_运行SQL文件.py                          # 默认运行 sql/01_核对留存率.sql
    python sql/03_运行SQL文件.py sql/你的另一个查询.sql      # 运行指定文件

要求:.sql 文件里只放一条 SELECT 查询,不要写 USE(脚本已自动使用 game_analysis 库)。
"""
import os
import sys
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parent.parent
sql_file = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "sql" / "01_核对留存率.sql"
if not sql_file.is_absolute():
    sql_file = ROOT / sql_file

# 去掉注释行,只保留查询本身
lines = [ln for ln in sql_file.read_text(encoding="utf-8").splitlines() if not ln.strip().startswith("--")]
query = "\n".join(lines).strip().rstrip(";")

conn = pymysql.connect(
    host=os.environ.get("MYSQL_HOST", "localhost"),
    port=int(os.environ.get("MYSQL_PORT", "3306")),
    user=os.environ.get("MYSQL_USER", "root"),
    password=os.environ.get("MYSQL_PASSWORD", ""),
    database="game_analysis",
    charset="utf8mb4",
)
try:
    with conn.cursor() as cur:
        cur.execute(query)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
finally:
    conn.close()

widths = [max(len(str(x)) for x in [c] + [r[i] for r in rows]) for i, c in enumerate(cols)]
print(" | ".join(str(c).ljust(w) for c, w in zip(cols, widths)))
print("-+-".join("-" * w for w in widths))
for r in rows:
    print(" | ".join(str(v).ljust(w) for v, w in zip(r, widths)))
