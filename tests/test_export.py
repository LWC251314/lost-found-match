"""管理后台导出测试：权限校验、CSV 编码与字段内容。"""
import unittest

from tests import AppTestCase


class ExportTest(AppTestCase):
    def setUp(self):
        super().setUp()
        self.admin = self.create_user("root", role="admin", real_name="管理员")
        self.uid = self.create_user("alice", real_name="张同学")
        self.item_id = self.create_item(
            self.uid, item_type="found", title="黑色雨伞", location="图书馆一楼大厅"
        )

    def test_export_requires_admin(self):
        resp = self.client.get("/admin/export/items.csv")
        self.assertEqual(resp.status_code, 302)
        self.login(self.client, "alice")
        resp = self.client.get("/admin/export/items.csv")
        self.assertEqual(resp.status_code, 302)
        self.assertNotEqual(resp.headers["Location"], "/admin/export/items.csv")

    def test_export_items_csv(self):
        self.login(self.client, "root")
        resp = self.client.get("/admin/export/items.csv")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp.headers.get("Content-Type", ""))
        self.assertIn("attachment", resp.headers.get("Content-Disposition", ""))
        text = resp.get_data(as_text=True)
        self.assertTrue(text.startswith("\ufeff"))
        self.assertIn("ID,类型,标题,类别,颜色,地点,事件时间,状态,发布账号,发布人,创建时间", text)
        self.assertIn("黑色雨伞", text)
        self.assertIn("张同学", text)

    def test_export_claims_csv(self):
        self.db.execute(
            """INSERT INTO claims (item_id, applicant_id, message, verify_input, status, created_at)
               VALUES (?,?,?,?,?,?)""",
            (self.item_id, self.admin, "我的雨伞", "黑色", "pending", "2026-12-30 10:00:00"),
        )
        self.login(self.client, "root")
        resp = self.client.get("/admin/export/claims.csv")
        self.assertEqual(resp.status_code, 200)
        text = resp.get_data(as_text=True)
        self.assertIn("黑色雨伞", text)
        self.assertIn("我的雨伞", text)
        self.assertIn("待审核", text)
