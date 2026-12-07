"""
持久服务层 —— 只碰 MySQL，不参与毫秒级限流判定。

承担：账号落库、消息归档、审计日志、历史游标分页。
MySQL 是不可替代的权威源（指导书 4.1）。
"""
import threading
import time

import pymysql

import config
from .realtime import RealtimeService


def fmt_time(value):
    """兼容 datetime 与 str 两种 send_time 存储形态。"""
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def connect():
    return pymysql.connect(
        host=config.MYSQL_HOST, port=config.MYSQL_PORT,
        user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
        database=config.MYSQL_DB, charset=config.MYSQL_CHARSET,
        autocommit=False, connect_timeout=5,
    )


class PersistentService:
    def __init__(self):
        self.mysql_available = True

    # ---------- 账号 ----------
    def create_user(self, nickname):
        """
        账号落库：唯一约束是昵称最终裁决。
        返回 True=成功，False=昵称已存在（约束冲突）。
        """
        try:
            conn = connect()
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO app_user (nickname, last_login_at) VALUES (%s, NOW(3))",
                    (nickname,),
                )
            conn.commit()
            conn.close()
            self.mysql_available = True
            return True
        except pymysql.err.IntegrityError:
            conn.rollback() if 'conn' in locals() else None
            if 'conn' in locals():
                conn.close()
            return False
        except Exception:
            self.mysql_available = False
            raise

    def touch_login(self, nickname):
        try:
            conn = connect()
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE app_user SET last_login_at=NOW(3), status=1 WHERE nickname=%s",
                    (nickname,),
                )
            conn.commit()
            conn.close()
            self.mysql_available = True
        except Exception:
            self.mysql_available = False

    def all_nicknames(self):
        conn = connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT nickname FROM app_user")
                return [r[0] for r in cur.fetchall()]
        finally:
            conn.close()

    # ---------- 审计 ----------
    def audit(self, nickname, action, source_ip=None):
        try:
            conn = connect()
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO audit_log (nickname, action, source_ip) VALUES (%s,%s,%s)",
                    (nickname, action, source_ip),
                )
            conn.commit()
            conn.close()
        except Exception:
            self.mysql_available = False

    # ---------- 消息归档 ----------
    def archive_messages(self, messages):
        """
        批量归档：INSERT IGNORE 靠幂等键唯一约束丢弃重复。
        返回实际插入行数。
        """
        if not messages:
            return 0
        conn = connect()
        try:
            with conn.cursor() as cur:
                rows = [(m["idempotency_key"], m["nickname"], m["content"], m["send_time"])
                        for m in messages]
                cur.executemany(
                    "INSERT IGNORE INTO chat_message "
                    "(idempotency_key, nickname, content, send_time) VALUES (%s,%s,%s,%s)",
                    rows,
                )
                inserted = cur.rowcount
            conn.commit()
            self.mysql_available = True
            return inserted
        except Exception:
            conn.rollback()
            self.mysql_available = False
            raise
        finally:
            conn.close()

    def recent_messages(self, limit=200):
        """取最近 N 条用于重建热窗口（可重建）。"""
        conn = connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT idempotency_key, nickname, content, send_time "
                    "FROM chat_message ORDER BY id DESC LIMIT %s", (limit,),
                )
                rows = cur.fetchall()
            return [{"idempotency_key": r[0], "nickname": r[1],
                     "content": r[2], "send_time": fmt_time(r[3])}
                    for r in reversed(rows)]
        finally:
            conn.close()

    def history_page(self, before_id=None, page_size=20):
        """
        游标分页：按主键倒序向前翻，不重不漏（F6）。
        返回 (消息列表, 是否有更早的页)。
        """
        conn = connect()
        try:
            with conn.cursor() as cur:
                if before_id:
                    cur.execute(
                        "SELECT id, idempotency_key, nickname, content, send_time "
                        "FROM chat_message WHERE id < %s ORDER BY id DESC LIMIT %s",
                        (before_id, page_size + 1),
                    )
                else:
                    cur.execute(
                        "SELECT id, idempotency_key, nickname, content, send_time "
                        "FROM chat_message ORDER BY id DESC LIMIT %s",
                        (page_size + 1,),
                    )
                rows = cur.fetchall()
            has_older = len(rows) > page_size
            rows = rows[:page_size]
            items = [{"id": r[0], "idempotency_key": r[1], "nickname": r[2],
                      "content": r[3], "send_time": fmt_time(r[4])}
                     for r in rows]
            return items, has_older
        finally:
            conn.close()

    def count_messages(self):
        conn = connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM chat_message")
                return cur.fetchone()[0]
        finally:
            conn.close()

    # ---------- 对账 ----------
    def reconcile(self, sent_count):
        """对账：MySQL 消息总数与发送数差异（N4 验收差异为 0）。"""
        return {"sent": sent_count, "in_mysql": self.count_messages(),
                "diff": sent_count - self.count_messages()}


class ArchiveWorker:
    """写后异步落库：每 1 秒把 Redis 队列中的消息批量写入 MySQL（N3 ≤3 秒）。"""

    def __init__(self, realtime=None, interval=1.0):
        self.rt = realtime or RealtimeService()
        self.ps = PersistentService()
        self.interval = interval
        self._stop = threading.Event()
        self._thread = None
        self.total_archived = 0

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)

    def _run(self):
        while not self._stop.is_set():
            try:
                pending = self.rt.pending_archive_count()
                if pending:
                    batch = self.rt.dequeue_archive_batch(limit=200)
                    if batch:
                        try:
                            inserted = self.ps.archive_messages(batch)
                            self.total_archived += inserted
                        except Exception:
                            # 归档失败：消息放回队列头部，等待重试（补写机制）
                            for m in reversed(batch):
                                import json
                                self.rt.r.lpush(self.rt.p + "archive:pending",
                                                json.dumps(m, ensure_ascii=False))
            except Exception:
                pass
            self._stop.wait(self.interval)

    def flush_once(self):
        """手动触发一次归档（供测试与重建脚本调用）。"""
        pending = self.rt.pending_archive_count()
        batch = self.rt.dequeue_archive_batch(limit=1000)
        if batch:
            n = self.ps.archive_messages(batch)
            self.total_archived += n
            return n
        return 0
