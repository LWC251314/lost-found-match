"""项目配置：可通过环境变量覆盖默认值，便于部署与测试。"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    SECRET_KEY = os.environ.get("LF_SECRET_KEY", "lost-found-campus-2026-secret")
    DB_PATH = os.environ.get("LF_DB_PATH", os.path.join(BASE_DIR, "data", "lost_found.db"))
    UPLOAD_DIR = os.environ.get("LF_UPLOAD_DIR", os.path.join(BASE_DIR, "app", "static", "uploads"))
    MAX_UPLOAD_SIZE = 2 * 1024 * 1024
    HOST = os.environ.get("LF_HOST", "127.0.0.1")
    PORT = int(os.environ.get("LF_PORT", "5000"))
