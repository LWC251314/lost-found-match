"""页面与端到端流程测试：注册、发布、匹配、认领、审核、管理后台。"""
import io
import os
import unittest
from datetime import datetime, timedelta

from tests import AppTestCase

_NOW = datetime.now()
FOUND_TIME = (_NOW - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")
LOST_TIME = (_NOW - timedelta(hours=2, minutes=30)).strftime("%Y-%m-%d %H:%M")

FOUND_PAYLOAD = {
    "type": "found",
    "title": "黑色折叠雨伞",
    "category": "生活用品",
    "color": "黑色",
    "location": "图书馆二楼自习室",
    "event_time": FOUND_TIME,
    "description": "在图书馆二楼自习室捡到一把黑色折叠雨伞，伞柄有小熊挂件，已交到服务台",
    "verify_question": "雨伞挂件是什么？",
    "verify_answer": "棕色小熊挂件",
}

LOST_PAYLOAD = {
    "type": "lost",
    "title": "黑色折叠雨伞",
    "category": "生活用品",
    "color": "黑色",
    "location": "图书馆一楼大厅",
    "event_time": LOST_TIME,
    "description": "折叠雨伞 黑色 自动伞，伞柄上挂着一个棕色小熊挂件",
    "verify_question": "",
    "verify_answer": "",
}


class PublicRoutesTest(AppTestCase):
    def test_public_pages(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("校园失物招领", home.text)
        hall = self.client.get("/items")
        self.assertEqual(hall.status_code, 200)
        self.assertIn("信息大厅", hall.text)
        searched = self.client.get("/items?type=lost&q=雨伞")
        self.assertEqual(searched.status_code, 200)
        css = self.client.get("/static/css/style.css")
        self.assertEqual(css.status_code, 200)
        self.assertIn("text/css", css.headers.get("Content-Type", ""))
        self.assertEqual(self.client.get("/static/css/not-exist.css").status_code, 404)

    def test_missing_item_returns_404_page(self):
        resp = self.client.get("/items/9999")
        self.assertEqual(resp.status_code, 404)
        self.assertIn("404", resp.text)


class PublishAndMatchFlowTest(AppTestCase):
    def test_register_publish_match_and_claim_flow(self):
        owner = self.new_client()
        finder = self.new_client()
        self.register(owner, "owner1", "物主")
        self.register(finder, "finder1", "失主")

        resp = owner.post("/items/new", data=FOUND_PAYLOAD)
        self.assertEqual(resp.status_code, 302)
        found_id = int(resp.location.rsplit("/", 1)[-1])

        resp = finder.post("/items/new", data=LOST_PAYLOAD)
        self.assertEqual(resp.status_code, 302)
        lost_id = int(resp.location.rsplit("/", 1)[-1])

        match = self.db.query_one(
            "SELECT * FROM matches WHERE lost_item_id=? AND found_item_id=?", (lost_id, found_id)
        )
        self.assertIsNotNone(match)
        self.assertGreaterEqual(match["score"], 0.45)
        self.assertIn("类别一致", match["reasons"])

        detail = finder.get("/items/%d" % lost_id)
        self.assertEqual(detail.status_code, 200)
        self.assertIn("智能匹配推荐", detail.text)
        self.assertIn("类别一致", detail.text)
        self.assertIn("匹配度", detail.text)

        center = finder.get("/matches")
        self.assertEqual(center.status_code, 200)
        self.assertIn("智能匹配中心", center.text)
        self.assertIn("黑色折叠雨伞", center.text)

        claimed = finder.post(
            "/items/%d/claims" % found_id,
            data={"verify_input": "棕色小熊挂件", "message": "是我在图书馆丢的"},
        )
        self.assertEqual(claimed.status_code, 302)
        self.assertEqual(self.get_item(found_id)["status"], "claiming")

        received = owner.get("/claims/received")
        self.assertEqual(received.status_code, 200)
        self.assertIn("棕色小熊挂件", received.text)
        self.assertIn("待审核", received.text)

        claim_id = self.db.query_one("SELECT id FROM claims WHERE item_id=?", (found_id,))["id"]
        reviewed = owner.post("/claims/%d/review" % claim_id, data={"action": "approve", "note": "核对无误"})
        self.assertEqual(reviewed.status_code, 302)
        self.assertEqual(self.get_item(found_id)["status"], "closed")
        self.assertEqual(self.get_item(lost_id)["status"], "closed")

        my_claims = finder.get("/claims/my")
        self.assertEqual(my_claims.status_code, 200)
        self.assertIn("核对无误", my_claims.text)
        self.assertIn("已通过", my_claims.text)

    def test_cannot_claim_own_item_via_route(self):
        owner = self.new_client()
        self.register(owner, "owner2", "物主")
        resp = owner.post("/items/new", data=FOUND_PAYLOAD)
        found_id = int(resp.location.rsplit("/", 1)[-1])
        resp = owner.post("/items/%d/claims" % found_id, data={"verify_input": "棕色小熊挂件"})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM claims"), 0)

    def test_matches_refresh(self):
        client = self.new_client()
        self.register(client, "refresher", "刷新用户")
        client.post("/items/new", data=LOST_PAYLOAD)
        resp = client.post("/matches/refresh", follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("重新计算匹配", resp.text)


class PublishValidationAndUploadTest(AppTestCase):
    def test_validation_errors(self):
        client = self.new_client()
        self.register(client, "validator", "校验用户")
        bad = dict(FOUND_PAYLOAD)
        bad.update({"title": "a", "description": "太短", "verify_question": "", "verify_answer": "", "event_time": "not-a-time"})
        resp = client.post("/items/new", data=bad)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("标题长度需为 2-50 个字符", resp.text)
        self.assertIn("请选择有效的日期时间", resp.text)
        self.assertIn("招领信息必须设置防冒领验证问题", resp.text)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM items"), 0)

    def test_future_event_time_rejected(self):
        client = self.new_client()
        self.register(client, "future", "未来时间")
        future = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        payload = dict(LOST_PAYLOAD)
        payload["event_time"] = future
        resp = client.post("/items/new", data=payload)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("事件时间不能晚于当前时间", resp.text)

    def test_image_extension_rejected(self):
        client = self.new_client()
        self.register(client, "uploader", "上传用户")
        payload = dict(LOST_PAYLOAD)
        payload["image"] = (io.BytesIO(b"MZ..."), "virus.exe", "application/octet-stream")
        resp = client.post("/items/new", data=payload)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("仅支持 png、jpg、jpeg、gif、webp 格式的图片", resp.text)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM items"), 0)

    def test_image_upload_saved_and_served(self):
        client = self.new_client()
        self.register(client, "uploader2", "上传用户")
        payload = dict(LOST_PAYLOAD)
        payload["image"] = (io.BytesIO(b"\x89PNG\r\n\x1a\nfake-image-content"), "umbrella.png", "image/png")
        resp = client.post("/items/new", data=payload)
        self.assertEqual(resp.status_code, 302)
        item = self.db.query_one("SELECT * FROM items ORDER BY id DESC LIMIT 1")
        self.assertTrue(item["image"].endswith(".png"))
        self.assertTrue(os.path.isfile(os.path.join(self.upload_dir, item["image"])))
        image_resp = client.get("/static/uploads/%s" % item["image"])
        self.assertEqual(image_resp.status_code, 200)
        self.assertEqual(image_resp.data, b"\x89PNG\r\n\x1a\nfake-image-content")


class MyItemsAndAdminTest(AppTestCase):
    def test_my_items_close_and_reopen(self):
        client = self.new_client()
        self.register(client, "manager", "发布者")
        resp = client.post("/items/new", data=FOUND_PAYLOAD)
        item_id = int(resp.location.rsplit("/", 1)[-1])
        page = client.get("/my/items")
        self.assertEqual(page.status_code, 200)
        self.assertIn("黑色折叠雨伞", page.text)
        self.assertEqual(client.post("/items/%d/close" % item_id).status_code, 302)
        self.assertEqual(self.get_item(item_id)["status"], "closed")
        self.assertEqual(client.post("/items/%d/reopen" % item_id).status_code, 302)
        self.assertEqual(self.get_item(item_id)["status"], "open")

    def test_admin_pages_and_role_toggle(self):
        self.create_user("demo_user", "secret123", real_name="演示用户")
        admin_client = self.new_client()
        self.create_user("admin_user", "secret123", role="admin", real_name="管理员")
        self.login(admin_client, "admin_user", "secret123")
        for path in ("/admin", "/admin/users", "/admin/items", "/admin/claims"):
            resp = admin_client.get(path)
            self.assertEqual(resp.status_code, 200, path)
        dashboard = admin_client.get("/admin")
        self.assertIn("数据看板", dashboard.text)
        self.assertIn("近 7 天发布趋势", dashboard.text)
        demo = self.get_user("demo_user")
        resp = admin_client.post("/admin/users/%d/role" % demo["id"])
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.get_user("demo_user")["role"], "admin")
        own = self.get_user("admin_user")
        resp = admin_client.post("/admin/users/%d/role" % own["id"], follow_redirects=True)
        self.assertIn("不能修改自己的角色", resp.text)

    def test_admin_claim_review_from_admin_page(self):
        owner = self.create_user("owner3", real_name="物主3")
        applicant = self.create_user("applicant3", real_name="申请人3")
        admin = self.create_user("admin3", role="admin", real_name="管理员3")
        found_id = self.create_item(owner, item_type="found", title="校园卡", category="证件卡类",
                                    color="蓝色", location="第一食堂", verify_question="姓名", verify_answer="王同学")
        self.db.execute(
            """INSERT INTO claims (item_id, applicant_id, message, verify_input, status, created_at)
               VALUES (?,?,?,?,?,datetime('now','localtime'))""",
            (found_id, applicant, "我的卡", "王同学", "pending"),
        )
        admin_client = self.new_client()
        self.login(admin_client, "admin3", "secret123")
        claim_id = self.db.query_one("SELECT id FROM claims WHERE item_id=?", (found_id,))["id"]
        resp = admin_client.post("/claims/%d/review" % claim_id, data={"action": "approve", "from": "admin", "note": "管理员核对"})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.location, "/admin/claims")
        self.assertEqual(self.get_item(found_id)["status"], "closed")


if __name__ == "__main__":
    unittest.main()
