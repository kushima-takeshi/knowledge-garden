import unittest
from unittest.mock import patch

import checks
import score


class ScopeTests(unittest.TestCase):
    def test_non_material(self):
        for path in ("PROFILE.md", "README.md", "learning-log/2026/note.md",
                     "x/y/LEARNING-NOTES.md", "docs/material-review.md", ".github/review/checks.py"):
            self.assertIsNone(checks.unit(path))

    def test_units(self):
        self.assertEqual(checks.unit("go/beginner-kit/cmd/api/main.go"), "go/beginner-kit")
        for path in ("sql/topics/a.md", "sql/topics/b.md", "x/course/lessons/01.md"):
            self.assertEqual(checks.unit(path), path)

    def test_progress(self):
        self.assertTrue(checks.checklist_only("- [ ] 第1回", "- [x] 第1回"))
        self.assertFalse(checks.checklist_only("- [ ] 第1回", "- [x] 第2回"))


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.data = {"head": "abcd", "base": "1234", "units": {"lesson": ["lesson.md"]},
                     "checks": {"lesson": [["sample", "ok"]]}}
        self.review = score.template(self.data)
        self.review["担当モデルと版"] = "テスト"
        self.item = self.review["教材"]["lesson"]
        for axis in score.AXES:
            for pair in self.values(axis):
                pair[:] = [5, ""]
        self.q = self.values("教材品質")
        self.f = self.values("個人適合性")

    def values(self, axis):
        return [v for group in self.item[axis].values() for v in group.values()]

    def result(self):
        return score.render(self.data, self.review)

    def test_threshold_and_separate_axes(self):
        for pair in self.q[:3]:
            pair[:] = [0, "根拠"]
        self.assertTrue(self.result()[0])
        self.q[3][:] = [4, "根拠"]
        self.assertFalse(self.result()[0])

    def test_exclusions(self):
        for pair in self.f[:2]:
            pair[:] = ["対象外", "目的外"]
        for pair in self.f[2:4]:
            pair[:] = [0, "根拠"]
        self.f[4][:] = [2, "根拠"]
        self.assertIn("77/90 → 85.56", self.result()[1])
        self.assertTrue(self.result()[0])
        self.f[4][:] = [1, "根拠"]
        self.assertFalse(self.result()[0])

    def test_pending(self):
        self.q[0][:] = ["未確認", "実行環境なし"]
        self.assertIn("保留", self.result()[1])
        self.assertFalse(self.result()[0])
        for pair in self.q:
            pair[:] = ["対象外", "対象外の理由"]
        self.assertFalse(self.result()[0])

    def test_veto(self):
        self.item["重大な問題"] = ["必須例の誤り"]
        self.assertFalse(self.result()[0])
        self.item["重大な問題"] = []
        for s in ("failed", "pending", "invalid"):
            self.data["checks"]["lesson"][0][1] = s
            self.assertFalse(self.result()[0])

    def test_reject_invalid(self):
        for pair in ([True, "理由"], [6, "理由"], [None, ""], [4, ""], ["対象外", ""]):
            self.q[0][:] = pair
            with self.assertRaises(ValueError):
                self.result()

    def test_recheck_and_stale_input(self):
        self.review["評価"] = "再評価"
        with self.assertRaises(ValueError):
            self.result()
        self.review["前回との差"] = "変更点"
        self.assertTrue(self.result()[0])
        self.review["head"] = "old"
        with self.assertRaises(ValueError):
            self.result()

    def test_multiple_materials(self):
        self.data["units"]["other"] = ["other.md"]
        self.data["checks"]["other"] = [["sample", "failed"]]
        with self.assertRaises(ValueError):
            self.result()
        self.review["教材"]["other"] = self.item
        ok, report = self.result()
        self.assertFalse(ok)
        self.assertIn("`lesson` — 合格", report)
        self.assertIn("`other` — 不合格", report)

    @patch("score.latest_run", return_value=None)
    @patch("score.pr_info", return_value={})
    def test_missing_run(self, *_):
        with self.assertRaises(ValueError):
            score.evidence("12")
