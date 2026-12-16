import json
import unittest
from unittest.mock import patch

import bot
import score


class BotTests(unittest.TestCase):
    def setUp(self):
        self.info = {"number": 7, "head": {"sha": "abc"}, "base": {"sha": "xyz"}}
        self.data = {"head": "abc", "base": "xyz", "units": {"lesson": ["lesson.md"]},
                     "checks": {"lesson": [["sample", "ok"]]}}
        self.review = score.template(self.data)
        self.review["担当モデルと版"] = "テスト"
        for axis in score.AXES:
            for group in self.review["教材"]["lesson"][axis].values():
                for pair in group.values():
                    pair[:] = [5, ""]

    @patch("score.gh")
    def test_same_commit_different_pr(self, gh):
        gh.return_value = json.dumps({"workflow_runs": [
            {"id": 2, "pull_requests": [{"number": 8}]},
            {"id": 1, "pull_requests": [{"number": 7}]}]})
        self.assertEqual(score.latest_run(self.info)["id"], 1)

    @patch("score.gh")
    def test_review_identity(self, gh):
        owner = bot.REPO.split("/")[0]
        marker = bot.MARKER.format("abc")
        gh.return_value = "\n".join(json.dumps(row) for row in
            [[owner, "abc", "通常のレビュー"], ["any", "abc", marker],
             [owner, "def", marker], [owner, "abc", marker]])
        self.assertEqual(bot.history(7), ["abc"])

    def payload(self, prior=(), head="abc"):
        self.info["head"]["sha"] = head
        with patch("score.evidence", return_value=self.data), \
                patch("score.pr_info", return_value=self.info), \
                patch("bot.history", return_value=prior):
            return bot.payload("7", self.review)

    @patch("score.gh")
    def test_log_record(self, gh):
        line = "verify\t教材を検証\t2026-12-15T09:00:00Z MATERIAL_CHECKS_V1 " + json.dumps(self.data)
        gh.return_value = "ignored MATERIAL_CHECKS_V1 {}\n" + line
        self.assertEqual(score.run_record(1), self.data)
        gh.return_value = line + "\n" + line
        with self.assertRaises(ValueError):
            score.run_record(1)

    def test_no_approval_or_changes_requested(self):
        for outcome in ("ok", "failed", "pending"):
            self.data["checks"]["lesson"][0][1] = outcome
            result = self.payload()
            self.assertEqual(result["action"], "COMMENT")
            self.assertEqual(result["commit_id"], "abc")
            self.assertTrue(result["review"].startswith(bot.MARKER.format("abc")))

    def test_duplicate_or_outdated(self):
        with self.assertRaises(ValueError):
            self.payload(["abc"])
        with self.assertRaises(ValueError):
            self.payload(head="new")

    def test_preserve_first_assessment(self):
        with self.assertRaises(ValueError):
            self.payload(["old"])
        self.review.update({"評価": "再評価", "前回との差": "未解消の点"})
        self.assertIn("未解消の点", self.payload(["old"])["review"])

    def test_reject_unwanted_mentions(self):
        self.review["作成ツール"] = "@invalid"
        with self.assertRaises(ValueError):
            self.payload()
