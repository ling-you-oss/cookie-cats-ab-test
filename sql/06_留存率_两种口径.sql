-- 06 两组留存率,两种口径并排(对应 notebook 02/03 第 9 节稳健性)
-- 每一行 = 一个「口径 x 实验组」。players=人数,d1_players/d7_players=第1/7天回来的人数
-- 口径 A 保留全部 90,189 人 / 口径 B 删除 userid=6390605 这 1 人(主分析)
-- 期望:B 口径 gate_30 44,699 人 D1=44.82% D7=19.02%,gate_40 45,489 人 D1=44.23% D7=18.20%
SELECT
    'A 保留异常玩家'                           AS caliber,
    version,
    COUNT(*)                                   AS players,
    SUM(retention_1)                           AS d1_players,
    SUM(retention_7)                           AS d7_players,
    ROUND(100.0 * AVG(retention_1), 2)         AS d1_pct,
    ROUND(100.0 * AVG(retention_7), 2)         AS d7_pct,
    ROUND(AVG(sum_gamerounds), 2)              AS avg_rounds
FROM players
GROUP BY version
UNION ALL
SELECT
    'B 删除1人(主分析)',
    version,
    COUNT(*),
    SUM(retention_1),
    SUM(retention_7),
    ROUND(100.0 * AVG(retention_1), 2),
    ROUND(100.0 * AVG(retention_7), 2),
    ROUND(AVG(sum_gamerounds), 2)
FROM players
WHERE userid <> 6390605
GROUP BY version
ORDER BY caliber, version;
