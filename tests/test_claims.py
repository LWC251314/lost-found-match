"""认领业务与状态流转测试。"""
import unittest

from app.services import claim_service, match_service
from app.validators import validate_claim
from tests import AppTestCase


class ClaimServiceTest(AppTestCase):
    def setUp(self):
        super().setUp()
        self.create_user("owner", real_name="物主")
        self.create_user("applicant", real_name="申请人")
        self.create_user("other", real_name="路人")
        self.owner = self.get_user("owner")
        self.applicant = self.get_user("applicant")
        self.other = self.get_user("other")
        self.found_id = self.create_item(
            self.owner["id"], item_type="found", title="黑色折叠雨伞",
            verify_question="挂件是什么？", verify_answer="棕色小熊挂件",
        )

    def _found(self):
        return self.get_item(self.found_id)

    def _make_claim(self, user=None):
        user = user or self.applicant
        ok, message = claim_service.create_claim(user, self._found(), "棕色小熊挂件", "是我的雨伞")
        self.assertTrue(ok, message)
        return self.db.query_one(
            "SELECT * FROM claims WHERE item_id=? AND applicant_id=?", (self.found_id, user["id"])
        )["id"]

    def test_create_claim_marks_item_claiming(self):
        claim_id = self._make_claim()
        claim = self.db.query_one("SELECT * FROM claims WHERE id=?", (claim_id,))
        self.assertEqual(claim["status"], "pending")
        self.assertEqual(claim["verify_input"], "棕色小熊挂件")
        self.assertEqual(self._found()["status"], "claiming")

    def test_cannot_claim_own_item(self):
        ok, message = claim_service.create_claim(self.owner, self._found(), "棕色小熊挂件")
        self.assertFalse(ok)
        self.assertIn("自己", message)

    def test_cannot_claim_lost_item(self):
        lost_id = self.create_item(self.other["id"], item_type="lost")
        ok, message = claim_service.create_claim(self.applicant, self.get_item(lost_id), "答案")
        self.assertFalse(ok)
        self.assertIn("招领信息", message)

    def test_cannot_claim_closed_item(self):
        self.db.execute("UPDATE items SET status='closed' WHERE id=?", (self.found_id,))
        ok, message = claim_service.create_claim(self.applicant, self._found(), "棕色小熊挂件")
        self.assertFalse(ok)

    def test_duplicate_claim_blocked(self):
        self._make_claim()
        ok, message = claim_service.create_claim(self.applicant, self._found(), "棕色小熊挂件")
        self.assertFalse(ok)
        self.assertIn("已提交过", message)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM claims"), 1)

    def test_blank_answer_rejected(self):
        ok, message = claim_service.create_claim(self.applicant, self._found(), "   ")
        self.assertFalse(ok)

    def test_validate_claim_form(self):
        data, errors = validate_claim({"verify_input": "", "message": "x" * 201})
        self.assertIn("verify_input", errors)
        self.assertIn("message", errors)
        data, errors = validate_claim({"verify_input": "小熊", "message": "是我的"})
        self.assertEqual(errors, {})

    def test_review_requires_owner_or_admin(self):
        claim_id = self._make_claim()
        ok, message = claim_service.review_claim(self.other, claim_id, "approve")
        self.assertFalse(ok)
        self.assertIn("无权", message)

    def test_reject_resets_item_to_open(self):
        claim_id = self._make_claim()
        ok, message = claim_service.review_claim(self.owner, claim_id, "reject", "回答不正确")
        self.assertTrue(ok)
        claim = self.db.query_one("SELECT * FROM claims WHERE id=?", (claim_id,))
        self.assertEqual(claim["status"], "rejected")
        self.assertEqual(claim["review_note"], "回答不正确")
        self.assertEqual(self._found()["status"], "open")

    def test_reject_keeps_claiming_when_other_pending(self):
        first = self._make_claim(self.applicant)
        self._make_claim(self.other)
        claim_service.review_claim(self.owner, first, "reject", "信息不符")
        self.assertEqual(self._found()["status"], "claiming")
        second = self.db.query_one("SELECT id FROM claims WHERE applicant_id=?", (self.other["id"],))["id"]
        claim_service.review_claim(self.owner, second, "reject", "也不符")
        self.assertEqual(self._found()["status"], "open")

    def test_approve_closes_item_and_rejects_others(self):
        first = self._make_claim(self.applicant)
        second = self._make_claim(self.other)
        ok, message = claim_service.review_claim(self.owner, first, "approve", "核对无误")
        self.assertTrue(ok)
        self.assertEqual(self.db.query_one("SELECT status FROM claims WHERE id=?", (first,))["status"], "approved")
        other_claim = self.db.query_one("SELECT * FROM claims WHERE id=?", (second,))
        self.assertEqual(other_claim["status"], "rejected")
        self.assertIn("已被他人认领", other_claim["review_note"])
        self.assertEqual(self._found()["status"], "closed")
        ok_again, message_again = claim_service.review_claim(self.owner, first, "approve")
        self.assertFalse(ok_again)
        self.assertIn("已处理", message_again)

    def test_approve_closes_matched_lost_item(self):
        lost_id = self.create_item(self.applicant["id"], item_type="lost")
        hits = match_service.run_matching_for_item(self.found_id)
        self.assertTrue(hits)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM matches WHERE lost_item_id=? AND found_item_id=?", (lost_id, self.found_id)), 1)
        claim_id = self._make_claim()
        ok, _ = claim_service.review_claim(self.owner, claim_id, "approve")
        self.assertTrue(ok)
        self.assertEqual(self.get_item(lost_id)["status"], "closed")
        self.assertEqual(self._found()["status"], "closed")

    def test_close_blocked_by_pending_claim(self):
        claim_id = self._make_claim()
        ok, message = claim_service.close_item(self.owner, self._found())
        self.assertFalse(ok)
        self.assertIn("待审核", message)
        claim_service.review_claim(self.owner, claim_id, "reject")
        ok, message = claim_service.close_item(self.owner, self._found())
        self.assertTrue(ok)
        self.assertEqual(self._found()["status"], "closed")
        ok, message = claim_service.reopen_item(self.owner, self._found())
        self.assertTrue(ok)
        self.assertEqual(self._found()["status"], "open")

    def test_only_owner_can_close_or_reopen(self):
        ok, _ = claim_service.close_item(self.other, self._found())
        self.assertFalse(ok)
        self.db.execute("UPDATE items SET status='closed' WHERE id=?", (self.found_id,))
        ok, _ = claim_service.reopen_item(self.other, self._found())
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
