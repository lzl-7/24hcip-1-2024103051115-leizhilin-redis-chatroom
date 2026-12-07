"""
项目一环境配置 —— 连接参数集中管理。
按实训指导书：MySQL 8.0（权威持久层）+ Redis 5.0（实时缓存与状态层）。

安全要求（实训提交 PPT）：不得提交真实口令密钥，用 .env.example 占位。
本模块从同目录 .env 读取连接参数；.env 已被 .gitignore 忽略，不会进仓库。
首次使用：把 .env.example 复制为 .env 并填入本机实际口令。
"""
import os


def _load_dotenv(path):
    """极简 .env 解析，避免引入 python-dotenv 依赖。"""
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))


def _get(key, default=""):
    return os.environ.get(key, default)


# MySQL —— 连接参数全部来自 .env，仓库中不留真实口令
MYSQL_HOST = _get("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(_get("MYSQL_PORT", "3306"))
MYSQL_USER = _get("MYSQL_USER", "chatapp")
MYSQL_PASSWORD = _get("MYSQL_PASSWORD", "")
MYSQL_DB = _get("MYSQL_DB", "chatroom_project1")
MYSQL_CHARSET = "utf8mb4"

# Redis —— 单机 6379，RDB + AOF 双持久化
REDIS_HOST = _get("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(_get("REDIS_PORT", "6379"))
REDIS_DB = int(_get("REDIS_DB", "0"))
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
