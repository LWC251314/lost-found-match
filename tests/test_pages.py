"""站点页面测试：使用帮助页与 robots.txt。"""
import unittest

from tests import AppTestCase


class PagesTest(AppTestCase):
    def test_about_page(self):
        resp = self.client.get("/about")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("常见问题", html)
        self.assertIn("验证问题", html)

    def test_robots_txt(self):
        resp = self.client.get("/robots.txt")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/plain", resp.headers.get("Content-Type", ""))
        text = resp.get_data(as_text=True)
        self.assertIn("Disallow: /admin", text)
        self.assertIn("Disallow: /api/", text)
        self.assertIn("Allow: /", text)
