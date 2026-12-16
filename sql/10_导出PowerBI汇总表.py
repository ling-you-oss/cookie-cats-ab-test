"""把 MySQL 里算好的汇总结果导出成 Power BI 要读的 CSV。

链路(单向):MySQL(sql/04-09 的查询) -> 本脚本(补 p 值、置信区间等) -> data/processed/powerbi/*.csv -> Power BI

用法:在 PyCharm 的 Terminal(项目根目录)里运行,不是 SQL 客户端,也不是 notebook:
    python sql/10_导出PowerBI汇总表.py
密码:优先读环境变量 MYSQL_PASSWORD,读不到会提示输入(输入时不显示)。
重复运行会覆盖旧文件,所以数据或 SQL 改了就重新运行一次。
"""
import getpass
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pymysql
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "powerbi"
OUT.mkdir(parents=True, exist_ok=True)

ORDER = ["0局", "1-5局", "6-20局", "21-100局", "100局以上"]
ALPHA_3 = 0.05 / 3      # 3 个指标(D1、D7、局数)同时检验的 Bonferroni 门槛
ALPHA_10 = 0.05 / 10    # 5 层 x 2 指标 = 10 个检验的门槛


def connect():
    return pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD") or getpass.getpass("MySQL 密码(不会显示):"),
        database="game_analysis",
        charset="utf8mb4",
    )


def run_sql(conn, name):
    text = (ROOT / "sql" / name).read_text(encoding="utf-8")
    query = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
    cur = conn.cursor()
    cur.execute(query)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    cur.close()
    out = pd.DataFrame(rows, columns=cols)
    for c in out.columns:               # MySQL 的 SUM/AVG 返回 Decimal,转成普通数字
        try:
            out[c] = pd.to_numeric(out[c])
        except (ValueError, TypeError):
            pass
    return out


def save(df, name):
    df.to_csv(OUT / name, index=False, encoding="utf-8-sig")     # utf-8-sig:Power BI 读中文列名不乱码
    print(f"已导出 {name}  ({len(df)} 行 x {df.shape[1]} 列)")


def two_prop(x0, n0, x1, n1):
    """x=回来的人数,n=人数;0=gate_30,1=gate_40。返回差(小数)、95% 区间、p 值。"""
    p0, p1 = x0 / n0, x1 / n1
    pool = (x0 + x1) / (n0 + n1)
    se_pool = np.sqrt(pool * (1 - pool) * (1 / n0 + 1 / n1))
    se = np.sqrt(p0 * (1 - p0) / n0 + p1 * (1 - p1) / n1)
    z = (p1 - p0) / se_pool
    return p1 - p0, p1 - p0 - 1.96 * se, p1 - p0 + 1.96 * se, 2 * stats.norm.sf(abs(z))


def main():
    conn = connect()
    try:
        t4 = run_sql(conn, "04_分组概况与SRM.sql")
        t5 = run_sql(conn, "05_异常值TOP5.sql")
        t6 = run_sql(conn, "06_留存率_两种口径.sql")
        t7 = run_sql(conn, "07_活跃度分层.sql")
        t8 = run_sql(conn, "08_构成效应拆解.sql")
        t9 = run_sql(conn, "09_双比例z统计量.sql")
    finally:
        conn.close()

    # ---------- 1 数据可信度(红黄绿)----------
    chi2 = t4["chi2_part"].sum()
    p_srm = float(stats.chi2.sf(chi2, df=1))
    gap = int(t4.loc[t4["version"] == "gate_40", "players"].iloc[0] - t4.loc[t4["version"] == "gate_30", "players"].iloc[0])
    zero_n = int(t4["zero_round_players"].sum())
    contradict = int(t4["zero_but_d1"].sum())
    ratio = float(t5.loc[0, "x_of_next"])
    rows = [
        ("SRM 检验 p 值", p_srm, "p", "p<0.001 红;0.001≤p<0.01 黄;p≥0.01 绿",
         2 if p_srm < 0.001 else 1 if p_srm < 0.01 else 0),
        ("两组人数差(gate_40 − gate_30)", gap, "人", "仅展示,期望为 0",
         0 if abs(gap) < 1 else 1),
        ("0 局玩家的矛盾记录率(0 局却记录第 1 天回来)", contradict / zero_n * 100, "%", ">5% 黄,否则绿",
         1 if contradict / zero_n * 100 > 5 else 0),
        ("极端玩家:局数最多者是第 2 名的倍数", ratio, "倍", ">5 倍 黄,否则绿",
         1 if ratio > 5 else 0),
    ]
    cred = pd.DataFrame(rows, columns=["指标", "数值", "单位", "判定规则", "状态代码"])
    cred["状态"] = cred["状态代码"].map({0: "绿", 1: "黄", 2: "红"})
    save(cred, "pb_01_数据可信度.csv")

    # ---------- 2 分组概况 ----------
    g = t4[["version", "players", "expected", "zero_round_players", "zero_pct"]].copy()
    g.columns = ["实验组", "人数", "期望人数", "0局人数", "0局占比(%)"]
    g["占总人数(%)"] = (g["人数"] / g["人数"].sum() * 100).round(2)
    save(g, "pb_02_分组概况.csv")

    # ---------- 3 留存率(两种口径)----------
    r = t6.rename(columns={"caliber": "口径", "version": "实验组", "players": "人数", "d1_players": "D1回来人数",
                           "d7_players": "D7回来人数", "d1_pct": "D1留存率(%)", "d7_pct": "D7留存率(%)",
                           "avg_rounds": "人均局数"})
    save(r, "pb_03_留存率.csv")

    # ---------- 4 核心指标检验(主分析口径)----------
    rows = []
    for _, x in t9.iterrows():
        d, lo, hi, p = two_prop(x["x0"], x["n0"], x["x1"], x["n1"])
        rows.append({"指标": x["metric"], "gate_30留存率(%)": x["p0_pct"], "gate_40留存率(%)": x["p1_pct"],
                     "差(个百分点)": round(d * 100, 3), "95%区间下限(pp)": round(lo * 100, 3),
                     "95%区间上限(pp)": round(hi * 100, 3), "z": x["z"], "p值": round(p, 5),
                     "折算人数": round(d * x["n1"]), "相对变化(%)": round(d / (x["x0"] / x["n0"]) * 100, 2),
                     "显著(0.05)": "是" if p < 0.05 else "否",
                     "显著(Bonferroni 0.0167)": "是" if p < ALPHA_3 else "否"})
    save(pd.DataFrame(rows), "pb_04_核心指标检验.csv")

    # ---------- 5 分层留存 ----------
    l = t7.rename(columns={"layer_no": "层序号", "layer_name": "活跃度层", "version": "实验组", "players": "人数",
                           "share_pct": "占本组(%)", "d1_players": "D1回来人数", "d7_players": "D7回来人数",
                           "d1_pct": "D1留存率(%)", "d7_pct": "D7留存率(%)"})
    save(l, "pb_05_分层留存.csv")

    # ---------- 6 分层差异(每层、每指标的 gate_40 − gate_30)----------
    rows = []
    for name, cnt_col, rate_col in [("D1", "d1_players", "d1_pct"), ("D7", "d7_players", "d7_pct")]:
        for _, lay in t7.drop_duplicates("layer_no").iterrows():
            a = t7[(t7["layer_no"] == lay["layer_no"]) & (t7["version"] == "gate_30")].iloc[0]
            b = t7[(t7["layer_no"] == lay["layer_no"]) & (t7["version"] == "gate_40")].iloc[0]
            d, lo, hi, p = two_prop(a[cnt_col], a["players"], b[cnt_col], b["players"])
            rows.append({"层序号": int(lay["layer_no"]), "活跃度层": lay["layer_name"], "指标": name,
                         "差(个百分点)": round(d * 100, 3), "95%区间下限(pp)": round(lo * 100, 3),
                         "95%区间上限(pp)": round(hi * 100, 3), "p值": round(p, 5),
                         "折算人数": round(d * b["players"]),
                         "显著(Bonferroni 0.005)": "是" if p < ALPHA_10 else "否"})
    save(pd.DataFrame(rows), "pb_06_分层差异.csv")

    # ---------- 7 构成效应拆解(长表,方便画柱状图)----------
    rows = []
    for _, x in t8.iterrows():
        for label, col in [("总差距", "total_pp"), ("构成效应", "mix_pp"), ("层内效应", "within_pp")]:
            rows.append({"指标": x["metric"], "效应类型": label, "值(个百分点)": x[col]})
    save(pd.DataFrame(rows), "pb_07_构成效应.csv")

    print("\n全部完成。输出目录:", OUT)


if __name__ == "__main__":
    main()
