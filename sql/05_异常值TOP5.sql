-- 05 异常值:局数最多的 5 个玩家(对应 notebook 01)
-- 每一行 = 一个玩家。rank_no=按局数从高到低的名次,x_of_next=该玩家局数是「下一名」的多少倍
-- 第 1 名应该是 userid=6390605(gate_30,49,854 局),约为第 2 名的 16.8 倍
-- LEAD() 是窗口函数:在排好序的结果里取「下一行」的值,MySQL 需要 8.0 以上版本
SELECT
    userid,
    version,
    sum_gamerounds,
    ROW_NUMBER() OVER (ORDER BY sum_gamerounds DESC)                   AS rank_no,
    ROUND(sum_gamerounds * 1.0
          / LEAD(sum_gamerounds) OVER (ORDER BY sum_gamerounds DESC), 2) AS x_of_next
FROM players
ORDER BY sum_gamerounds DESC
LIMIT 5;
