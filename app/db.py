"""SQLite 访问层：连接管理、查询助手与数据初始化。"""
import os
import sqlite3
from datetime import datetime

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


class DotDict(dict):
    """支持点号访问的字典，便于模板中书写 item.title。"""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Database:
    def __init__(self, path):
        self.path = path

    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _run(self, sql, params=(), mode="write"):
        conn = self.connect()
        try:
            cursor = conn.execute(sql, params)
            if mode == "all":
                result = [DotDict(dict(row)) for row in cursor.fetchall()]
            elif mode == "one":
                row = cursor.fetchone()
                result = DotDict(dict(row)) if row else None
            elif mode == "scalar":
                row = cursor.fetchone()
                result = row[0] if row else None
            else:
                conn.commit()
                result = cursor.lastrowid
            return result
        finally:
            conn.close()

    def query(self, sql, params=()):
        return self._run(sql, params, mode="all")

    def query_one(self, sql, params=()):
        return self._run(sql, params, mode="one")

    def scalar(self, sql, params=(), default=0):
        value = self._run(sql, params, mode="scalar")
        return default if value is None else value

    def execute(self, sql, params=()):
        return self._run(sql, params, mode="write")

    def executescript(self, script):
        conn = self.connect()
        try:
            conn.executescript(script)
            conn.commit()
        finally:
            conn.close()


_db = None


def init_db(path, reset=False):
    """初始化数据库：创建目录、执行建表脚本并注册全局连接对象。"""
    global _db
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    if reset and os.path.exists(path):
        os.remove(path)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as handle:
        schema = handle.read()
    database = Database(path)
    database.executescript(schema)
    _db = database
    return database


def get_db():
    if _db is None:
        raise RuntimeError("数据库尚未初始化，请先调用 init_db()")
    return _db
