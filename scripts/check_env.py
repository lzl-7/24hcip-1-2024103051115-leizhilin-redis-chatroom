"""
环境自检：一次性验证 Python / MySQL / Redis / Flask 全链路。
运行：.venv\\Scripts\\python.exe scripts\\check_env.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
import redis
import flask
import config

OK = "[OK]"
FAIL = "[FAIL]"
results = []


def check(label, fn):
    try:
        detail = fn()
        results.append(True)
        print(f"{OK} {label}: {detail}")
    except Exception as e:
        results.append(False)
        print(f"{FAIL} {label}: {type(e).__name__}: {e}")


def check_python():
    return f"Python {sys.version.split()[0]}"


def check_flask():
    import importlib.metadata
    return f"Flask {importlib.metadata.version('flask')}"


def check_mysql():
    conn = pymysql.connect(
        host=config.MYSQL_HOST, port=config.MYSQL_PORT,
        user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
        database=config.MYSQL_DB, charset=config.MYSQL_CHARSET,
        connect_timeout=5,
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION()")
            ver = cur.fetchone()[0]
            cur.execute("SHOW TABLES")
            tables = [r[0] for r in cur.fetchall()]
        return f"MySQL {ver}, tables={tables or '(empty, 请先执行 sql/schema.sql)'}"
    finally:
        conn.close()


def check_redis():
    r = redis.Redis(
        host=config.REDIS_HOST, port=config.REDIS_PORT, db=config.REDIS_DB,
        decode_responses=config.REDIS_DECODE_RESPONSES, socket_connect_timeout=5,
        protocol=config.REDIS_PROTOCOL,
    )
    pong = r.ping()
    info = r.info("server")
    return f"Redis {info['redis_version']}, PING={pong}"


def check_redis_write():
    r = redis.Redis(host=config.REDIS_HOST, port=config.REDIS_PORT,
                    db=config.REDIS_DB, decode_responses=True, protocol=config.REDIS_PROTOCOL)
    k = config.KEY_PREFIX + "env:selftest"
    r.set(k, "ok", ex=10)
    v = r.get(k)
    r.delete(k)
    assert v == "ok", "写入回读不一致"
    return "读写正常（测试 key 已清理）"


print("=" * 60)
print("项目一环境自检 —— Redis 聊天室")
print("=" * 60)
check("Python", check_python)
check("Flask", check_flask)
check("MySQL 连接", check_mysql)
check("Redis 连接", check_redis)
check("Redis 读写", check_redis_write)
print("=" * 60)
passed = sum(results)
total = len(results)
print(f"结果：{passed}/{total} 通过")
if passed == total:
    print("环境已就绪，可以开始写代码。")
else:
    print("有项目未通过，请按上面的 [FAIL] 提示排查。")
    sys.exit(1)
