"""认证、会话与权限测试。"""
import unittest

from app.security import hash_password, verify_password
from tests import AppTestCase


class PasswordHashTest(unittest.TestCase):
    def test_hash_and_verify(self):
        stored = hash_password("abc123456")
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))
        self.assertNotIn("abc123456", stored)
        self.assertTrue(verify_password("abc123456", stored))
        self.assertFalse(verify_password("wrong-pass", stored))
        self.assertFalse(verify_password("x", "malformed"))

    def test_salt_is_random(self):
        self.assertNotEqual(hash_password("same-password"), hash_password("same-password"))


class AuthFlowTest(AppTestCase):
    def test_register_success_and_auto_login(self):
        resp = self.client.post(
            "/auth/register",
            data={"username": "alice", "password": "secret123", "password2": "secret123", "real_name": "爱丽丝"},
        )
        self.assertEqual(resp.status_code, 302)
        user = self.get_user("alice")
        self.assertIsNotNone(user)
        self.assertEqual(user["role"], "user")
        self.assertEqual(user["real_name"], "爱丽丝")
        self.assertNotEqual(user["password_hash"], "secret123")
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("爱丽丝", home.text)
        self.assertIn("退出", home.text)

    def test_register_validation_errors(self):
        resp = self.client.post(
            "/auth/register",
            data={"username": "ab", "password": "123", "password2": "456", "real_name": ""},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("用户名需为 3-20 位", resp.text)
        self.assertIn("密码长度不能少于 6 位", resp.text)
        self.assertIn("请填写姓名或昵称", resp.text)
        self.assertIsNone(self.get_user("ab"))

    def test_register_duplicate_username(self):
        self.create_user("bob")
        resp = self.client.post(
            "/auth/register",
            data={"username": "bob", "password": "secret123", "password2": "secret123", "real_name": "鲍勃"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("该用户名已被注册", resp.text)

    def test_login_wrong_password(self):
        self.create_user("carol", "rightpass1")
        resp = self.client.post("/auth/login", data={"username": "carol", "password": "wrongpass1"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("用户名或密码错误", resp.text)
        self.assertIsNone(self.client.get_cookie("session"))

    def test_login_and_logout(self):
        self.create_user("dave", "rightpass1", real_name="大卫")
        resp = self.client.post("/auth/login", data={"username": "dave", "password": "rightpass1"})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.location, "/")
        self.assertIn("大卫", self.client.get("/").text)
        out = self.client.get("/auth/logout", follow_redirects=True)
        self.assertEqual(out.status_code, 200)
        self.assertIn("您已安全退出", out.text)
        self.assertNotIn("退出", self.client.get("/").text)

    def test_login_required_redirects_to_login(self):
        resp = self.client.get("/items/new")
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.location.startswith("/auth/login"))
        resp = self.client.post("/matches/refresh")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login", resp.location)

    def test_open_redirect_is_blocked(self):
        self.create_user("eve", "rightpass1")
        resp = self.client.post(
            "/auth/login",
            data={"username": "eve", "password": "rightpass1", "next": "https://evil.example.com/phish"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.location, "/")

    def test_admin_required(self):
        self.create_user("normal", "rightpass1", role="user")
        self.login(self.client, "normal", "rightpass1")
        resp = self.client.get("/admin")
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.location, "/")

        admin_client = self.new_client()
        self.create_user("root", "rightpass1", role="admin")
        self.login(admin_client, "root", "rightpass1")
        resp = admin_client.get("/admin")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("数据看板", resp.text)


if __name__ == "__main__":
    unittest.main()
