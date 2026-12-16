-- MySQL 建库建表(导入脚本会自动执行本文件,你也可以在 MySQL Workbench 里手动运行)
-- 注意:本文件的注释里不要出现英文分号,导入脚本是按分号切分语句的

CREATE DATABASE IF NOT EXISTS game_analysis
    DEFAULT CHARACTER SET utf8mb4;

USE game_analysis;

DROP TABLE IF EXISTS players;

CREATE TABLE players (
    userid         INT         NOT NULL,
    version        VARCHAR(10) NOT NULL COMMENT 'gate_30 对照组 / gate_40 实验组',
    sum_gamerounds INT         NOT NULL COMMENT '安装后前14天的游戏局数',
    retention_1    TINYINT(1)  NOT NULL COMMENT '1=第1天回来过 0=没有',
    retention_7    TINYINT(1)  NOT NULL COMMENT '1=第7天回来过 0=没有',
    PRIMARY KEY (userid),
    INDEX idx_version (version)
) ENGINE = InnoDB;
