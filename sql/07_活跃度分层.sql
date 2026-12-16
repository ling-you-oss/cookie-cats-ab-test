-- 07 活跃度分层(对应 notebook 02 第 3 节),主分析口径(删 userid=6390605)
-- 每一行 = 「一个层 × 一个实验组」。层按玩家自己的 14 天总局数划分:
--   0局 / 1-5局 / 6-20局 / 21-100局 / 100局以上
-- players=该格人数,d1_players/d7_players=该格第1/7天回来的人数,share_pct=该格人数占「本组」的百分比
-- 注意:局数是事后变量(分流之后才产生),分层只能描述,不能当成因果分组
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
)
SELECT
    layer_no,
    CASE layer_no WHEN 1 THEN '0局' WHEN 2 THEN '1-5局' WHEN 3 THEN '6-20局'
                  WHEN 4 THEN '21-100局' ELSE '100局以上' END      AS layer_name,
    version,
    COUNT(*)                                                      AS players,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY version), 2) AS share_pct,
    SUM(retention_1)                                              AS d1_players,
    SUM(retention_7)                                              AS d7_players,
    ROUND(100.0 * AVG(retention_1), 2)                            AS d1_pct,
    ROUND(100.0 * AVG(retention_7), 2)                            AS d7_pct
FROM base
GROUP BY layer_no, version
ORDER BY layer_no, version;
