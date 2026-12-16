-- 04 分组概况与 SRM(对应 notebook 01):每组多少人、期望多少人、0 局玩家有多少
-- 每一行 = 一个实验组。players=人数,expected=若严格 50:50 分流该组应有的人数
-- chi2_part = (实际-期望)^2 / 期望,两行加起来就是 SRM 的卡方统计量(应约 6.90)
-- 0 局玩家里 zero_but_d1 / zero_but_d7 是「0 局却记录了第1天/第7天回来」的矛盾记录
SELECT
    version,
    COUNT(*)                                                   AS players,
    SUM(COUNT(*)) OVER () / 2.0                                AS expected,
    POWER(COUNT(*) - SUM(COUNT(*)) OVER () / 2.0, 2)
        / (SUM(COUNT(*)) OVER () / 2.0)                        AS chi2_part,
    SUM(CASE WHEN sum_gamerounds = 0 THEN 1 ELSE 0 END)        AS zero_round_players,
    ROUND(100.0 * SUM(CASE WHEN sum_gamerounds = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS zero_pct,
    SUM(CASE WHEN sum_gamerounds = 0 AND retention_1 = 1 THEN 1 ELSE 0 END) AS zero_but_d1,
    SUM(CASE WHEN sum_gamerounds = 0 AND retention_7 = 1 THEN 1 ELSE 0 END) AS zero_but_d7
FROM players
GROUP BY version
ORDER BY version;
