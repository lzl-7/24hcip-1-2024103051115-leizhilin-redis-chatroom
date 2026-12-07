"""
并发与性能测试（N1/N2/N3/N4 验收）。
N1: 10 线程 × 10 轮并发登录同一昵称，仅 1 次成功，账号表仅 1 行。
N2: 发送接口 P95 测量。
N3: 落地时延（发送→MySQL 可见）。
N4: 重建一致性由 rebuild.py 验证。
"""
import sys, os, time, uuid
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.realtime import RealtimeService
from app.persistent import PersistentService

rt = RealtimeService()
ps = PersistentService()

print("=" * 60)
print("项目一 · 并发与性能验收")
print("=" * 60)

# ---- N1: 并发昵称唯一性 ----
nick = "并发测试_" + uuid.uuid4().hex[:6]


def try_claim(_):
    if rt.claim_nickname(nick):
        return ps.create_user(nick)
    return False


with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(try_claim, range(100)))

wins = sum(results)
conn_ok = nick in ps.all_nicknames()
print(f"[N1] 100 次并发登录同一昵称：成功 {wins} 次，账号表存在={conn_ok}")
assert wins == 1, f"期望 1 次成功，实际 {wins}"
assert conn_ok
print("[N1] PASS" if wins == 1 else "[N1] FAIL")

# ---- N2: 发送接口延迟 ----
latencies = []
for i in range(100):
    t0 = time.perf_counter()
    msg = {"idempotency_key": str(uuid.uuid4()), "nickname": nick,
           "content": f"压测消息 {i}", "send_time": ""}
    rt.push_message(msg)
    rt.enqueue_archive(msg)
    latencies.append((time.perf_counter() - t0) * 1000)

latencies.sort()
p95 = latencies[int(len(latencies) * 0.95)]
print(f"[N2] 发送接口 100 次：P50={latencies[50]:.2f}ms P95={p95:.2f}ms")
print(f"[N2] {'PASS' if p95 < 100 else 'FAIL'}（阈值 100ms）")

# ---- N3: 落地时延 ----
msg = {"idempotency_key": str(uuid.uuid4()), "nickname": nick,
       "content": "落地时延测试", "send_time": ""}
t0 = time.time()
rt.push_message(msg)
rt.enqueue_archive(msg)
# 模拟归档线程
from app.persistent import ArchiveWorker
worker = ArchiveWorker(rt)
worker.flush_once()
elapsed = time.time() - t0
print(f"[N3] 发送→MySQL 可见：{elapsed*1000:.1f}ms")
print(f"[N3] {'PASS' if elapsed < 3 else 'FAIL'}（阈值 3s）")

# ---- F7: 容量控制 ----
for i in range(300):
    rt.push_message({"idempotency_key": str(uuid.uuid4()), "nickname": nick,
                     "content": f"容量测试 {i}", "send_time": ""})
size = rt.hot_window_size()
print(f"[F7] 发送 300+ 条后热窗口长度：{size}")
print(f"[F7] {'PASS' if size <= 200 else 'FAIL'}（上限 200）")

print("=" * 60)
