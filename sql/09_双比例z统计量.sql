-- 09 双比例 z 检验的统计量(对应 notebook 03 第 3 节),主分析口径(删 userid=6390605)
-- 每一行 = 一个指标(D1 或 D7)。n0/x0=gate_30 的人数/回来的人数,n1/x1=gate_40 的
--   diff_pp = gate_40 留存率 - gate_30 留存率(个百分点)
--   se_pool = 合并留存率算出的标准误(检验用)  z = diff / se_pool
-- SQL 里没有现成的 p 值函数,p 值在 notebook 里用 z 算(双侧):期望 D1 z=-1.79 / D7 z=-3.16
WITH s AS (
    SELECT
        SUM(CASE WHEN version = 'gate_30' THEN 1 ELSE 0 END)           AS n0,
        SUM(CASE WHEN version = 'gate_40' THEN 1 ELSE 0 END)           AS n1,
        SUM(CASE WHEN version = 'gate_30' THEN retention_1 ELSE 0 END) AS d1_x0,
        SUM(CASE WHEN version = 'gate_40' THEN retention_1 ELSE 0 END) AS d1_x1,
        SUM(CASE WHEN version = 'gate_30' THEN retention_7 ELSE 0 END) AS d7_x0,
        SUM(CASE WHEN version = 'gate_40' THEN retention_7 ELSE 0 END) AS d7_x1
    FROM players
    WHERE userid <> 6390605
),
m AS (      -- 每个指标一行,先把 x0 / x1 摆好
    SELECT 'D1' AS metric, n0, n1, d1_x0 AS x0, d1_x1 AS x1 FROM s
    UNION ALL
    SELECT 'D7', n0, n1, d7_x0, d7_x1 FROM s
),
t AS (
    SELECT metric, n0, n1, x0, x1,
           x0 * 1.0 / n0 AS p0, x1 * 1.0 / n1 AS p1,
           (x0 + x1) * 1.0 / (n0 + n1) AS p_pool
    FROM m
)
SELECT
    metric, n0, x0, n1, x1,
    ROUND(100 * p0, 3)                                   AS p0_pct,
    ROUND(100 * p1, 3)                                   AS p1_pct,
    ROUND(100 * (p1 - p0), 3)                            AS diff_pp,
    ROUND(SQRT(p_pool * (1 - p_pool) * (1.0 / n0 + 1.0 / n1)), 6) AS se_pool,
    ROUND((p1 - p0) / SQRT(p_pool * (1 - p_pool) * (1.0 / n0 + 1.0 / n1)), 3) AS z
FROM t
ORDER BY metric;
