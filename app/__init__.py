"""应用工厂：组装 Flask 应用、SQLite 数据库、Jinja2 全局函数与全部蓝图。"""
import os

from flask import Flask, get_flashed_messages, g, render_template, send_from_directory, session

from config import Config
from app import db as db_module
from app import helpers

VIEW_MODULES = ['main', 'auth', 'items', 'matches', 'claims', 'admin', 'profile', 'api', 'pages']


def _load_user():
    """根据会话中的 user_id 加载当前登录用户到 g.user。"""
    g.user = None
    uid = session.get("user_id")
    if not uid:
        return
    user = db_module.get_db().query_one(
        "SELECT id, username, real_name, student_id, phone, role, created_at FROM users WHERE id=?",
        (uid,),
    )
    if user:
        g.user = user
    else:
        session.pop("user_id", None)


def _inject_globals():
    """为所有模板注入当前用户、闪现消息与待审核认领数量。"""
    pending_received = 0
    if g.get("user"):
        pending_received = db_module.get_db().scalar(
            "SELECT COUNT(*) FROM claims c JOIN items i ON i.id = c.item_id WHERE i.user_id=? AND c.status='pending'",
            (g.user["id"],),
            default=0,
        )
    return {
        "current_user": g.get("user"),
        "flashes": get_flashed_messages(with_categories=True),
        "pending_received_count": pending_received,
    }


def create_app(db_path=None, upload_dir=None, secret_key=None, debug=False):
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, "app", "templates"),
        static_folder=os.path.join(base_dir, "app", "static"),
    )
    app.config.update(
        SECRET_KEY=secret_key or Config.SECRET_KEY,
        DB_PATH=db_path or Config.DB_PATH,
        UPLOAD_DIR=upload_dir or Config.UPLOAD_DIR,
        MAX_UPLOAD_SIZE=Config.MAX_UPLOAD_SIZE,
        DEBUG=debug,
    )
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
    db_module.init_db(app.config["DB_PATH"])

    # 模板中直接调用的展示助手（fmt_dt / score_pct / truncate 等）
    app.jinja_env.globals.update(helpers.TEMPLATE_HELPERS)

    app.before_request(_load_user)
    app.context_processor(_inject_globals)

    @app.route("/static/uploads/<path:filename>")
    def uploaded_file(filename):
        """上传图片统一保存在 UPLOAD_DIR，通过静态路径对外访问。"""
        return send_from_directory(app.config["UPLOAD_DIR"], filename)

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html", page_title="页面不存在"), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/500.html", page_title="服务器内部错误"), 500

    for name in VIEW_MODULES:
        module = __import__("app.views.%s" % name, fromlist=["bp"])
        app.register_blueprint(module.bp)

    return app
