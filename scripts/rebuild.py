"""
Redis 清空后的重建脚本（指导书 5.4 / 表8 / N4）。
重建两类可重建数据：
  1. 昵称占用集合 —— 从 MySQL 账号表全量重建
  2. 热消息窗口   —— 从 MySQL 最近 200 条重建
不可重建的三类（令牌/在线/活跃）需重新登录，属易失状态。
输出对账结果，差异必须为 0。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.realtime import RealtimeService
from app.persistent import PersistentService

rt = RealtimeService()
ps = PersistentService()

print("=" * 60)
print("Redis 重建脚本 —— 项目一")
print("=" * 60)

# 1) 重建昵称集合
nicks = ps.all_nicknames()
n = rt.rebuild_nicknames(nicks)
print(f"[OK] 昵称集合重建：{n} 个（MySQL 账号表 {len(nicks)} 行）")

# 2) 重建热窗口
recent = ps.recent_messages(200)
size = rt.rebuild_hot_window(recent)
print(f"[OK] 热消息窗口重建：{size} 条（上限 200）")

# 3) 对账：MySQL 消息数 vs Redis 热窗口 + 归档队列
mysql_count = ps.count_messages()
redis_total = size + rt.pending_archive_count()
print("-" * 60)
print(f"MySQL 消息总数     : {mysql_count}")
print(f"Redis 热窗口+队列  : {redis_total}")
print(f"说明：热窗口最多 200 条，其余历史只在 MySQL，差异属正常分层。")

# 4) 一致性校验：重建后昵称集合与账号表逐项比对
redis_nicks = sorted(rt.online_users())  # 占位检查用 nicknames 集合
from_rt = sorted(rt.r.smembers(rt.p + "nicknames"))
diff = set(nicks) ^ set(from_rt)
print(f"昵称集合与 MySQL 差异：{len(diff)} 项")
if diff:
    print("  差异项:", diff)
    sys.exit(1)

# 5) 热窗口逐条与 MySQL 最近 200 条比对（幂等键）
from_rt_msgs = [m["idempotency_key"] for m in rt.read_hot_messages(200)]
from_db_msgs = [m["idempotency_key"] for m in reversed(ps.recent_messages(200))]
msg_diff = set(from_rt_msgs) ^ set(from_db_msgs)
print(f"热窗口与 MySQL 最近 200 条差异：{len(msg_diff)} 条")
if msg_diff:
    print("  差异:", msg_diff)
    sys.exit(1)

print("=" * 60)
print("重建完成，对账通过（差异为 0）。")
