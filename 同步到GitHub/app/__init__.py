"""项目一：Redis 聊天室应用包。"""
from flask import Flask
from .views import bp
from .persistent import ArchiveWorker


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "project1-chatroom-dev-key"
    app.register_blueprint(bp)

    # 写后异步落库：后台线程每 1 秒批量归档，满足 N3（落地 ≤3 秒）
    worker = ArchiveWorker(interval=1.0)
    worker.start()
    app.extensions["archive_worker"] = worker

    @app.teardown_appcontext
    def shutdown_worker(exception=None):
        pass  # 线程为 daemon，随进程退出；不要在每个请求结束时停止

    return app
