"""应用工厂（数据库接入版本）：初始化 SQLite 并注册蓝图。"""
import os

from flask import Flask
from config import Config
from app import db as db_module

VIEW_MODULES = ["main"]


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
        DEBUG=debug,
    )
    db_module.init_db(app.config["DB_PATH"])
    for name in VIEW_MODULES:
        module = __import__("app.views.%s" % name, fromlist=["bp"])
        app.register_blueprint(module.bp)
    return app
