"""开放接口测试：物品查询分页筛选与统计指标 JSON。"""
import unittest

from tests import AppTestCase


class ApiTest(AppTestCase):
    def setUp(self):
        super().setUp()
        uid = self.create_user("alice")
        for index in range(3):
            self.create_item(uid, item_type="lost", title="黑色雨伞%d" % index)
        self.create_item(uid, item_type="found", title="校园卡")

    def test_items_api_filter_and_shape(self):
        resp = self.client.get("/api/items?type=lost&page=1")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("application/json", resp.headers.get("Content-Type", ""))
        data = resp.get_json()
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["pages"], 1)
        self.assertEqual(len(data["items"]), 3)
        self.assertTrue(all(row["type"] == "lost" for row in data["items"]))
        self.assertEqual(
            set(data["items"][0].keys()),
            {"id", "type", "title", "category", "color", "location", "event_time", "status", "created_at"},
        )

    def test_items_api_keyword_and_invalid_page(self):
        data = self.client.get("/api/items?q=校园卡").get_json()
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["title"], "校园卡")
        data = self.client.get("/api/items?page=abc").get_json()
        self.assertEqual(data["page"], 1)
        data = self.client.get("/api/items?page=99").get_json()
        self.assertEqual(data["page"], data["pages"])

    def test_stats_api(self):
        resp = self.client.get("/api/stats")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["total_items"], 4)
        self.assertEqual(data["total_users"], 1)
        self.assertEqual(data["total_lost"], 3)
        self.assertIn("resolve_rate", data)
