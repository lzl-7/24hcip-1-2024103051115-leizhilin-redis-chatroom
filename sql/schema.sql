-- ============================================================
-- 项目一：用 Redis 开发一个聊天室网站
-- MySQL 8.0 权威持久层 —— 建库建表脚本
-- 依据实训指导书 5.2 节：账号表 / 消息表 / 审计表
-- 执行方式：mysql -u root -p < sql/schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS chatroom_project1
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE chatroom_project1;

-- 账号表：昵称唯一约束是"昵称占用"的最终裁决
CREATE TABLE IF NOT EXISTS app_user (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  nickname      VARCHAR(32)     NOT NULL                COMMENT '昵称（1-32 位）',
  created_at    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  last_login_at DATETIME(3)     NULL     DEFAULT NULL    COMMENT '最近登录时间',
  status        TINYINT         NOT NULL DEFAULT 1       COMMENT '状态：1=在线 0=离线',
  PRIMARY KEY (id),
  UNIQUE KEY uk_app_user_nickname (nickname)            COMMENT '昵称唯一约束',
  KEY idx_app_user_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='账号表';

-- 消息表：幂等键唯一约束保证重复归档被丢弃
CREATE TABLE IF NOT EXISTS chat_message (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  idempotency_key VARCHAR(64) NOT NULL               COMMENT '幂等键（Redis 消息体与 MySQL 共用同一值）',
  nickname    VARCHAR(32)     NOT NULL               COMMENT '昵称（冗余存储，读历史不关联账号表）',
  content     VARCHAR(500)    NOT NULL               COMMENT '消息内容（单条不超过 500 字）',
  send_time   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '发送时间',
  seq_no      BIGINT UNSIGNED NOT NULL DEFAULT 0     COMMENT '序号（昵称+序号复合索引用）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_chat_message_idem (idempotency_key)  COMMENT '幂等键唯一约束',
  KEY idx_chat_message_time (send_time)              COMMENT '时间索引',
  KEY idx_chat_message_nick_seq (nickname, seq_no)   COMMENT '昵称+序号复合索引'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='消息表（冷区，历史归档）';

-- 审计表：登录/登出行为留痕
CREATE TABLE IF NOT EXISTS audit_log (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  nickname   VARCHAR(32)     NOT NULL               COMMENT '昵称',
  action     VARCHAR(16)     NOT NULL               COMMENT '动作：login / logout',
  source_ip  VARCHAR(64)     NULL     DEFAULT NULL  COMMENT '来源 IP',
  created_at DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '时间',
  PRIMARY KEY (id),
  KEY idx_audit_nick_time (nickname, created_at)     COMMENT '昵称+时间复合索引'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审计表';

-- 验证
SHOW TABLES;
