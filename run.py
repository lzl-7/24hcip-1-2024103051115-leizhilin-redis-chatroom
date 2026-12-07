"""应用入口：启动 Flask + 后台归档线程。"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    # debug/reloader 会起两个进程导致归档线程重复，因此关闭 reloader
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
