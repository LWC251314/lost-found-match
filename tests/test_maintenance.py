"""数据维护测试：超期物品自动归档与待审认领联动驳回。"""
import unittest
from datetime import datetime, timedelta

from app.db import now_str
from app.services import claim_service
from tests import AppTestCase


def _days_ago(days):
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M")


class MaintenanceTest(AppTestCase):
    def test_close_stale_items_archives_only_expired(self):
        uid = self.create_user("alice")
        old_id = self.create_item(uid, item_type="found", title="旧校园卡", event_time=_days_ago(90))
        fresh_id = self.create_item(uid, item_type="found", title="新校园卡", event_time=_days_ago(3))
        self.assertEqual(claim_service.close_stale_items(days=30), 1)
        self.assertEqual(self.get_item(old_id)["status"], "closed")
        self.assertEqual(self.get_item(fresh_id)["status"], "open")

    def test_close_stale_items_rejects_pending_claims(self):
        owner = self.create_user("alice")
        applicant = self.create_user("bob")
        item_id = self.create_item(
            owner, item_type="found", title="旧雨伞", event_time=_days_ago(120), status="claiming"
        )
        self.db.execute(
            """INSERT INTO claims (item_id, applicant_id, message, verify_input, status, created_at)
               VALUES (?,?,?,?,?,?)""",
            (item_id, applicant, "我的雨伞", "黑色", "pending", now_str()),
        )
        self.assertEqual(claim_service.close_stale_items(days=30), 1)
        claim = self.db.query_one("SELECT * FROM claims WHERE item_id=?", (item_id,))
        self.assertEqual(claim["status"], "rejected")
        self.assertIn("自动归档", claim["review_note"])
