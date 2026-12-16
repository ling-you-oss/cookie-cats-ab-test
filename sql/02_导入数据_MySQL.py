"""把 data/raw/cookie_cats.csv 导入 MySQL 的 game_analysis.players 表。

用法(在项目根目录运行):
    1. 安装依赖:    pip install pymysql
    2. 设置连接信息(见下方「环境变量」),密码不要写进代码或提交到 GitHub
    3. 先试运行(不连数据库,只检查 CSV 能否正常解析):
           python sql/02_导入数据_MySQL.py --dry-run
    4. 正式导入:
           python sql/02_导入数据_MySQL.py

环境变量(PowerShell 示例):
    $env:MYSQL_HOST="localhost"
    $env:MYSQL_PORT="3306"
    $env:MYSQL_USER="root"
    $env:MYSQL_PASSWORD="你的密码"
"""
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "raw" / "cookie_cats.csv"
DDL_PATH = ROOT / "sql" / "00_建表.sql"
BATCH = 5000


def read_rows():
    """读取 CSV,把 True/False 转成 1/0。"""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return [
            (
                int(r["userid"]),
                r["version"],
                int(r["sum_gamerounds"]),
                1 if r["retention_1"] == "True" else 0,
                1 if r["retention_7"] == "True" else 0,
            )
            for r in csv.DictReader(f)
        ]


def split_statements(sql_text):
    """按分号切分 SQL 文件,去掉空语句和纯注释行。"""
    stmts = []
    for part in sql_text.split(";"):
        lines = [ln for ln in part.splitlines() if ln.strip() and not ln.strip().startswith("--")]
        if lines:
            stmts.append("\n".join(lines))
    return stmts


def main():
    rows = read_rows()
    stmts = split_statements(DDL_PATH.read_text(encoding="utf-8"))
    print(f"CSV 读取成功:{len(rows)} 行;建表脚本共 {len(stmts)} 条语句")

    if "--dry-run" in sys.argv:
        print("试运行结束,未连接数据库。")
        return

    import pymysql  # 放在这里,试运行时不需要安装

    conn = pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            for s in stmts:
                cur.execute(s)
            sql = "INSERT INTO players VALUES (%s, %s, %s, %s, %s)"
            for i in range(0, len(rows), BATCH):
                cur.executemany(sql, rows[i : i + BATCH])
            conn.commit()
            cur.execute("SELECT COUNT(*) FROM players")
            print(f"导入完成,players 表现有 {cur.fetchone()[0]} 行")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
