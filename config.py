"""
项目一环境配置 —— 连接参数集中管理。
按实训指导书：MySQL 8.0（权威持久层）+ Redis 5.0（实时缓存与状态层）。
"""

# MySQL —— 已创建的专用账号，仅授权 chatroom_project1 库
MYSQL_HOST = "127.0.0.1"
MYSQL_PORT = 3306
MYSQL_USER = "chatapp"
MYSQL_PASSWORD = "chatapp_pwd"
MYSQL_DB = "chatroom_project1"
MYSQL_CHARSET = "utf8mb4"

# Redis —— 单机 6379，RDB + AOF 双持久化
REDIS_HOST = "127.0.0.1"
REDIS_PORT = 6379
REDIS_DB = 0
REDIS_DECODE_RESPONSES = True
# Redis 5.0 不支持 RESP3，显式指定协议 2 避免 redis-py 的降级警告
REDIS_PROTOCOL = 2

# Redis key 统一前缀（指导书 5.2 要求：统一前缀并在文档中登记）
KEY_PREFIX = "p1:chat:"

# 六类 key 定义（语义 / 数据类型 / 过期策略 / 能否重建）
REDIS_KEYS = {
    "nickname_set":   {"key": KEY_PREFIX + "nicknames",   "type": "Set",    "ttl": None,  "rebuildable": True},
    "session_token":  {"key": KEY_PREFIX + "token:",      "type": "String", "ttl": 1800,  "rebuildable": False},
    "hot_window":     {"key": KEY_PREFIX + "hot:msgs",    "type": "List",   "ttl": None,  "rebuildable": True},
    "online_set":     {"key": KEY_PREFIX + "online",      "type": "Set",    "ttl": None,  "rebuildable": False},
    "active_map":     {"key": KEY_PREFIX + "active",      "type": "Hash",   "ttl": None,  "rebuildable": False},
    "spam_guard":     {"key": KEY_PREFIX + "spam:",       "type": "String", "ttl": 120,   "rebuildable": False},
}

# 热消息窗口长度（指导书 F7：发 300 条后窗口长度不超过 200）
HOT_WINDOW_MAX = 200
# 会话令牌有效期 30 分钟（指导书 F2）
SESSION_TTL_SECONDS = 1800
# 刷屏判定窗口 120 秒（指导书 5.2）
SPAM_TTL_SECONDS = 120
