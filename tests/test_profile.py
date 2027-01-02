"""个人中心测试：登录保护、资料修改查重与密码修改。"""
import unittest

from tests import AppTestCase


class ProfileTest(AppTestCase):
    def test_profile_requires_login(self):
        resp = self.client.get("/auth/profile")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login", resp.headers["Location"])

    def test_update_profile_success(self):
        self.create_user("alice", real_name="爱丽丝")
        self.login(self.client, "alice")
        resp = self.client.post(
            "/auth/profile",
            data={"real_name": "张同学", "student_id": "2427406030", "phone": "13800001111"},
        )
        self.assertEqual(resp.status_code, 302)
        user = self.get_user("alice")
        self.assertEqual(user["real_name"], "张同学")
        self.assertEqual(user["student_id"], "2427406030")
        self.assertEqual(user["phone"], "13800001111")

    def test_update_profile_validation_and_student_id_unique(self):
        self.create_user("alice", real_name="爱丽丝")
        self.create_user("bob", real_name="鲍勃", student_id="2427406030")
        self.login(self.client, "alice")
        resp = self.client.post(
            "/auth/profile", data={"real_name": "", "student_id": "x", "phone": "123"}
        )
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("请填写姓名或昵称", html)
        self.assertIn("学号格式不正确", html)
        self.assertIn("手机号格式不正确", html)
        resp = self.client.post(
            "/auth/profile", data={"real_name": "爱丽丝", "student_id": "2427406030", "phone": ""}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("该学号已被其他账号绑定", resp.get_data(as_text=True))
        self.assertEqual(self.get_user("alice")["student_id"], "")

    def test_change_password(self):
        self.create_user("alice", password="oldpass1", real_name="爱丽丝")
        self.login(self.client, "alice", "oldpass1")
        resp = self.client.post(
            "/auth/password",
            data={"old_password": "wrongpass", "new_password": "newpass1", "new_password2": "newpass1"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("当前密码不正确", resp.get_data(as_text=True))
        resp = self.client.post(
            "/auth/password",
            data={"old_password": "oldpass1", "new_password": "newpass1", "new_password2": "newpass1"},
        )
        self.assertEqual(resp.status_code, 302)
        fresh = self.new_client()
        self.assertEqual(
            fresh.post("/auth/login", data={"username": "alice", "password": "oldpass1"}).status_code, 200
        )
        self.assertEqual(self.login(fresh, "alice", "newpass1").status_code, 302)
