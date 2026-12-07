"""
实时服务层 —— 只碰 Redis，不落库、不做历史分页。

硬性约束（指导书 4.3）：
  A2 一切"判断加写入"必须单条命令完成，不得先读后写。
  A3 Redis 不作唯一数据源；key 分可重建 / 可丢弃两类（见 config.REDIS_KEYS）。

六类 key：
  昵称占用集合(Set) / 会话令牌(String) / 热消息窗口(List) /
  在线集合(Set) / 活跃时间映射(Hash) / 刷屏限制标记(String)
"""
import json
import secrets
import time

import redis

import config


class RealtimeService:
    def __init__(self, client=None):
        self.r = client or redis.Redis(
            host=config.REDIS_HOST, port=config.REDIS_PORT, db=config.REDIS_DB,
            decode_responses=config.REDIS_DECODE_RESPONSES,
            protocol=config.REDIS_PROTOCOL,
            socket_connect_timeout=5, socket_timeout=5,
        )
        self.p = config.KEY_PREFIX

    # ---------- 1. 昵称占用集合（Set，原子去重） ----------
    def claim_nickname(self, nickname):
        """SADD 单条命令完成"判断+写入"：返回 1 成功、0 已占用。"""
        return self.r.sadd(self.p + "nicknames", nickname) == 1

    def release_nickname(self, nickname):
        self.r.srem(self.p + "nicknames", nickname)

    def rebuild_nicknames(self, nicknames):
        """从 MySQL 账号表全量重建昵称集合（可重建）。"""
        key = self.p + "nicknames"
        self.r.delete(key)
        if nicknames:
            self.r.sadd(key, *nicknames)
        return self.r.scard(key)

    # ---------- 2. 会话令牌（String，必须带过期） ----------
    def issue_token(self, nickname):
        token = secrets.token_urlsafe(32)
        # SET NX EX：单条命令，带 30 分钟过期
        ok = self.r.set(self.p + "token:" + token, nickname,
                        ex=config.SESSION_TTL_SECONDS, nx=True)
        return token if ok else None

    def resolve_token(self, token):
        """读令牌并续期（滑动会话：30 分钟无操作需重新登录）。"""
        if not token:
            return None
        key = self.p + "token:" + token
        nick = self.r.get(key)
        if nick:
            self.r.expire(key, config.SESSION_TTL_SECONDS)
        return nick

    def revoke_token(self, token):
        if token:
            self.r.delete(self.p + "token:" + token)

    # ---------- 3. 热消息窗口（List，靠裁剪控长） ----------
    def push_message(self, message):
        """
        写热窗口并裁剪到 200 条：LPUSH + LTRIM 用管道一次往返完成。
        message: dict(idempotency_key, nickname, content, send_time)
        """
        key = self.p + "hot:msgs"
        pipe = self.r.pipeline(transaction=True)
        pipe.lpush(key, json.dumps(message, ensure_ascii=False))
        pipe.ltrim(key, 0, config.HOT_WINDOW_MAX - 1)
        pipe.execute()

    def read_hot_messages(self, count=20):
        """LRANGE 读取最近 N 条，返回按时间正序。"""
        raw = self.r.lrange(self.p + "hot:msgs", 0, count - 1)
        msgs = [json.loads(x) for x in raw]
        return list(reversed(msgs))

    def hot_window_size(self):
        return self.r.llen(self.p + "hot:msgs")

    def rebuild_hot_window(self, messages):
        """从 MySQL 最近 200 条重建热窗口（可重建）。"""
        key = self.p + "hot:msgs"
        self.r.delete(key)
        for m in messages:
            self.r.lpush(key, json.dumps(m, ensure_ascii=False))
        self.r.ltrim(key, 0, config.HOT_WINDOW_MAX - 1)
        return self.r.llen(key)

    # ---------- 4. 在线集合（Set，易失，不能重建） ----------
    def mark_online(self, nickname):
        self.r.sadd(self.p + "online", nickname)

    def mark_offline(self, nickname):
        self.r.srem(self.p + "online", nickname)
        self.r.hdel(self.p + "active", nickname)

    def online_users(self):
        return sorted(self.r.smembers(self.p + "online"))

    def online_count(self):
        return self.r.scard(self.p + "online")

    def sweep_offline(self, timeout_seconds=600):
        """
        清理 10 分钟无活动的在线用户：
        把超时昵称从在线集合移除（活跃时间在 Hash 中）。
        """
        active = self.r.hgetall(self.p + "active")
        now = time.time()
        expired = [n for n, ts in active.items()
                   if now - float(ts) > timeout_seconds]
        if expired:
            self.r.srem(self.p + "online", *expired)
            self.r.hdel(self.p + "active", *expired)
            self.r.srem(self.p + "nicknames", *expired)
        return expired

    # ---------- 5. 活跃时间映射（Hash，易失，不能重建） ----------
    def touch(self, nickname):
        self.r.hset(self.p + "active", nickname, str(time.time()))

    # ---------- 6. 刷屏限制标记（String，SET NX EX 单条命令） ----------
    def check_spam(self, nickname, content):
        """
        同一昵称 120 秒内重复内容判定，用 SET NX EX 单条命令完成"判断+写入"。
        返回 (是否被拒, 剩余秒数)。
        """
        import hashlib
        digest = hashlib.md5(content.encode("utf-8")).hexdigest()[:16]
        key = self.p + "spam:" + nickname + ":" + digest
        ok = self.r.set(key, "1", ex=config.SPAM_TTL_SECONDS, nx=True)
        if ok:
            return False, 0
        ttl = self.r.ttl(key)
        return True, max(ttl, 0)

    # ---------- 归档队列（Redis List，写后异步落库的缓冲） ----------
    def enqueue_archive(self, message):
        """消息先写热窗口，再入归档队列，由后台线程批量落 MySQL。"""
        self.r.rpush(self.p + "archive:pending",
                     json.dumps(message, ensure_ascii=False))

    def dequeue_archive_batch(self, limit=100):
        """用 Lua 原子弹出一批，避免多线程重复消费。"""
        lua = """
        local key = KEYS[1]
        local n = tonumber(ARGV[1])
        local vals = redis.call('LRANGE', key, 0, n - 1)
        if #vals > 0 then redis.call('LTRIM', key, #vals, -1) end
        return vals
        """
        vals = self.r.eval(lua, 1, self.p + "archive:pending", limit)
        return [json.loads(v) for v in vals]

    def pending_archive_count(self):
        return self.r.llen(self.p + "archive:pending")
