-- 08 构成效应 vs 层内效应拆解(对应 notebook 02 第 4 节)
-- 每一行 = 一个指标(D1 或 D7)。单位全部是「个百分点(pp)」,负数 = gate_40 比 gate_30 低
--   total_pp  = gate_40 整体留存率 - gate_30 整体留存率
--   mix_pp    = 构成效应 = Σ (gate_40层占比 - gate_30层占比) × gate_40该层留存率
--   within_pp = 层内效应 = Σ gate_30层占比 × (gate_40该层留存率 - gate_30该层留存率)
--   两者相加应等于 total_pp
-- 期望:D1 total=-0.592 mix=-0.512 within=-0.080 / D7 total=-0.818 mix=-0.085 within=-0.733
WITH base AS (
    SELECT
        version,
        retention_1,
        retention_7,
        CASE WHEN sum_gamerounds = 0   THEN 1
             WHEN sum_gamerounds <= 5  THEN 2
             WHEN sum_gamerounds <= 20 THEN 3
             WHEN sum_gamerounds <= 100 THEN 4
             ELSE 5 END AS layer_no
    FROM players
    WHERE userid <> 6390605
),
cell AS (   -- 每个「层 × 组」一行:人数与两个留存率(0~1 的小数)
    SELECT layer_no, version,
           COUNT(*) AS n, AVG(retention_1 * 1.0) AS r1, AVG(retention_7 * 1.0) AS r7
    FROM base GROUP BY layer_no, version
),
wide AS (   -- 把两个组并排到同一行:30 结尾 = gate_30,40 结尾 = gate_40,w = 层占比
    SELECT
        a.layer_no,
        a.n * 1.0 / SUM(a.n) OVER () AS w30, b.n * 1.0 / SUM(b.n) OVER () AS w40,
        a.r1 AS r1_30, b.r1 AS r1_40, a.r7 AS r7_30, b.r7 AS r7_40
    FROM cell AS a JOIN cell AS b ON a.layer_no = b.layer_no
    WHERE a.version = 'gate_30' AND b.version = 'gate_40'
)
SELECT 'D1' AS metric,
       ROUND(100 * SUM(w40 * r1_40 - w30 * r1_30), 3)         AS total_pp,
       ROUND(100 * SUM((w40 - w30) * r1_40), 3)               AS mix_pp,
       ROUND(100 * SUM(w30 * (r1_40 - r1_30)), 3)             AS within_pp
FROM wide
UNION ALL
SELECT 'D7',
       ROUND(100 * SUM(w40 * r7_40 - w30 * r7_30), 3),
       ROUND(100 * SUM((w40 - w30) * r7_40), 3),
       ROUND(100 * SUM(w30 * (r7_40 - r7_30)), 3)
FROM wide;
