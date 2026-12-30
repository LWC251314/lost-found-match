"""单元测试包：提供基于 Flask 测试客户端的公共测试基类。"""
import os
import shutil
import tempfile
import unittest

from app import create_app
from app.db import get_db, now_str
from app.security import hash_password


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="lf_test_")
        self.db_path = os.path.join(self.tmpdir, "test.sqlite")
        self.upload_dir = os.path.join(self.tmpdir, "uploads")
        self.app = create_app(
            db_path=self.db_path,
            upload_dir=self.upload_dir,
            secret_key="unit-test-secret",
            debug=False,
        )
        self.db = get_db()
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    # ---------- 测试数据构造助手 ----------
    def new_client(self):
        return self.app.test_client()

    def create_user(self, username, password="secret123", role="user", real_name=None, student_id="", phone=""):
        return self.db.execute(
            """INSERT INTO users (username, password_hash, real_name, student_id, phone, role, created_at)
               VALUES (?,?,?,?,?,?,?)""",
            (username, hash_password(password), real_name or username, student_id, phone, role, now_str()),
        )

    def login(self, client, username, password="secret123"):
        return client.post("/auth/login", data={"username": username, "password": password})

    def register(self, client, username, real_name, password="secret123"):
        resp = client.post(
            "/auth/register",
            data={"username": username, "password": password, "password2": password, "real_name": real_name},
        )
        self.assertEqual(resp.status_code, 302, resp.text[:500])
        return resp

    def create_item(self, user_id, item_type="lost", title="黑色折叠雨伞", category="生活用品",
                    color="黑色", location="图书馆一楼大厅", event_time="2026-12-20 15:00",
                    description="黑色折叠雨伞 自动伞，伞柄有棕色小熊挂件", status="open",
                    verify_question="", verify_answer=""):
        now = now_str()
        return self.db.execute(
            """INSERT INTO items (user_id, type, title, category, color, location, event_time,
               description, verify_question, verify_answer, status, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (user_id, item_type, title, category, color, location, event_time, description,
             verify_question, verify_answer, status, now, now),
        )

    def get_user(self, username):
        return self.db.query_one("SELECT * FROM users WHERE username=?", (username,))

    def get_item(self, item_id):
        return self.db.query_one("SELECT * FROM items WHERE id=?", (item_id,))
