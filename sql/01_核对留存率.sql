-- 用 SQL 计算两组的人数、D1/D7 留存率、人均局数(MySQL)
-- 运行前先执行:USE game_analysis;
-- 结果应与 Python 一致:gate_30 D1=44.82% D7=19.02%,gate_40 D1=44.23% D7=18.20%
SELECT
    version,
    COUNT(*)                                   AS players,
    ROUND(100.0 * AVG(retention_1), 2)         AS d1_retention_pct,
    ROUND(100.0 * AVG(retention_7), 2)         AS d7_retention_pct,
    ROUND(AVG(sum_gamerounds), 2)              AS avg_rounds,
    MAX(sum_gamerounds)                        AS max_rounds,
    SUM(CASE WHEN sum_gamerounds = 0 THEN 1 ELSE 0 END) AS zero_round_players
FROM players
GROUP BY version
ORDER BY version;
