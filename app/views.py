"""
视图层 —— 页面渲染、Cookie 下发、参数校验。
硬性约束 A1：本文件不出现任何 Redis / MySQL 客户端调用，全部经服务层。
"""
import time
import uuid
from datetime import datetime

from flask import (Blueprint, request, redirect, url_for, render_template,
                   jsonify, make_response, g)

from .realtime import RealtimeService
from .persistent import PersistentService

bp = Blueprint("main", __name__)

rt = RealtimeService()
ps = PersistentService()

COOKIE_TOKEN = "p1_token"


# ---------- 请求钩子：令牌解析 + 活跃打卡（视图层只调服务层） ----------
@bp.before_request
def load_session():
    g.nickname = None
    g.token = request.cookies.get(COOKIE_TOKEN)
    if g.token:
        g.nickname = rt.resolve_token(g.token)
        if g.nickname:
            rt.touch(g.nickname)


def require_login():
    """返回重定向响应，或 None 表示已登录。"""
    if not g.nickname:
        return redirect(url_for("main.login"))
    return None


# ---------- 登录 ----------
@bp.route("/", methods=["GET"])
@bp.route("/login", methods=["GET"])
def login():
    return render_template("login.html", error=request.args.get("error", ""))


@bp.route("/login", methods=["POST"])
def do_login():
    nickname = (request.form.get("nickname") or "").strip()
    if not (1 <= len(nickname) <= 32):
        return render_template("login.html", error="昵称需为 1-32 位字符")

    # 1) Redis SADD 原子占位（判断+写入单条命令）
    if not rt.claim_nickname(nickname):
        return render_template("login.html", error="该昵称已被占用，请换一个")

    # 2) MySQL 账号落库，唯一约束是最终裁决
    if not ps.create_user(nickname):
        rt.release_nickname(nickname)
        return render_template("login.html", error="该昵称已被注册，请换一个")

    # 3) 签发令牌并存 Cookie（Cookie 只放令牌，不放昵称等状态）
    token = rt.issue_token(nickname)
    rt.mark_online(nickname)
    rt.touch(nickname)
    ps.audit(nickname, "login", request.remote_addr)

    resp = make_response(redirect(url_for("main.chat")))
    resp.set_cookie(COOKIE_TOKEN, token, max_age=1800, httponly=True, samesite="Lax")
    return resp


# ---------- 聊天室 ----------
@bp.route("/chat", methods=["GET"])
def chat():
    redirect_resp = require_login()
    if redirect_resp:
        return redirect_resp

    # 清理 10 分钟无活动用户
    rt.sweep_offline(600)

    messages = rt.read_hot_messages(20)
    if not messages:
        # 旁路缓存未命中：回源 MySQL 最近 20 条并回填热窗口（只回填最近 200 条）
        from_db = ps.recent_messages(20)
        if from_db:
            rt.rebuild_hot_window(ps.recent_messages(200))
            messages = from_db

    online = rt.online_users()
    return render_template("chat.html", nickname=g.nickname, messages=messages,
                           online=online, online_count=len(online))


# ---------- 发送消息（AJAX） ----------
@bp.route("/api/send", methods=["POST"])
def api_send():
    redirect_resp = require_login()
    if redirect_resp:
        return jsonify({"ok": False, "error": "登录已过期，请重新登录"}), 401

    content = (request.json.get("content") or "").strip() if request.is_json else \
              (request.form.get("content") or "").strip()
    if not content:
        return jsonify({"ok": False, "error": "消息不能为空"}), 400
    if len(content) > 500:
        return jsonify({"ok": False, "error": "单条消息不超过 500 字"}), 400

    # 限流判定：SET NX EX 单条命令（F4）
    blocked, remain = rt.check_spam(g.nickname, content)
    if blocked:
        return jsonify({"ok": False, "error": f"120 秒内不要重复发送相同内容，请再等 {remain} 秒",
                        "remain": remain}), 429

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    msg = {
        "idempotency_key": str(uuid.uuid4()),
        "nickname": g.nickname,
        "content": content,
        "send_time": now,
    }
    # 写热窗口（同步，毫秒级）+ 入归档队列（异步落库）
    rt.push_message(msg)
    rt.enqueue_archive(msg)
    rt.touch(g.nickname)

    return jsonify({"ok": True, "message": msg})


# ---------- 轮询新消息 ----------
@bp.route("/api/messages", methods=["GET"])
def api_messages():
    redirect_resp = require_login()
    if redirect_resp:
        return jsonify({"ok": False, "error": "登录已过期"}), 401
    return jsonify({"ok": True, "messages": rt.read_hot_messages(20),
                    "online": rt.online_users()})


# ---------- 历史翻页 ----------
@bp.route("/history", methods=["GET"])
def history():
    redirect_resp = require_login()
    if redirect_resp:
        return redirect_resp
    try:
        before_id = int(request.args.get("before", 0)) or None
    except ValueError:
        before_id = None
    items, has_older = ps.history_page(before_id, 20)
    return render_template("history.html", messages=items, has_older=has_older,
                           nickname=g.nickname, before_id=items[-1]["id"] if items else None)


# ---------- 登出 ----------
@bp.route("/logout", methods=["GET", "POST"])
def logout():
    if g.nickname and g.token:
        ps.audit(g.nickname, "logout", request.remote_addr)
        rt.mark_offline(g.nickname)
        rt.revoke_token(g.token)
    resp = make_response(redirect(url_for("main.login")))
    resp.delete_cookie(COOKIE_TOKEN)
    return resp
