"""信息大厅排序测试：默认最新、最早、事件时间与非法参数回退。"""
import unittest

from tests import AppTestCase


class ListSortTest(AppTestCase):
    def setUp(self):
        super().setUp()
        uid = self.create_user("alice")
        self.create_item(uid, title="旧雨伞", event_time="2026-12-01 09:00")
        self.create_item(uid, title="新雨伞", event_time="2026-12-28 09:00")

    def test_default_order_is_latest_first(self):
        resp = self.client.get("/items")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertLess(html.find("新雨伞"), html.find("旧雨伞"))

    def test_sort_oldest(self):
        html = self.client.get("/items?sort=oldest").get_data(as_text=True)
        self.assertLess(html.find("旧雨伞"), html.find("新雨伞"))

    def test_sort_by_event_time_and_invalid_fallback(self):
        asc = self.client.get("/items?sort=event_asc").get_data(as_text=True)
        self.assertLess(asc.find("旧雨伞"), asc.find("新雨伞"))
        desc = self.client.get("/items?sort=event_desc").get_data(as_text=True)
        self.assertLess(desc.find("新雨伞"), desc.find("旧雨伞"))
        resp = self.client.get("/items?sort=drop_table")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("最新发布", html)
        self.assertLess(html.find("新雨伞"), html.find("旧雨伞"))
