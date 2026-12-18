import unittest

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

    def test_external_practice_is_provisional_even_when_markdown_passes(self):
        self.data["checks"]["lesson"] = [["Markdown と相対リンク", "ok"]]
        self.item["教材品質"]["再現性"]["記載の手順で期待結果を再現できる"] = [
            "未確認", "練習用リポジトリで PR の失敗と修正後の成功を確認する。"]
        ok, report = self.result()
        self.assertFalse(ok)
        self.assertIn("`lesson` — 一部未確認", report)
        self.assertIn("**動作検証** 一部未確認", report)
        self.assertIn("**教材品質** 暫定 95/95 → 100.00点（確認済み 19/20 観点）", report)
        self.assertIn("**個人適合性** 100/100 → 100.00点（優良）", report)
        self.assertIn("練習用リポジトリ", report)
        self.q[3][:] = [3, "例外の説明が不足"]
        self.assertIn("暫定 93/95 → 97.89点", self.result()[1])

    def test_unknown_and_excluded_are_distinct(self):
        self.f[0][:] = ["未確認", "学習記録を確認する"]
        self.f[1][:] = ["対象外", "目的外"]
        self.f[2][:] = [0, "必要な内容が欠落"]
        ok, report = self.result()
        self.assertFalse(ok)
        self.assertIn("**動作検証** 実施分は成功", report)
        self.assertIn("**個人適合性** 暫定 85/90 → 94.44点（確認済み 18/19 観点）", report)
        self.assertIn("目的外", report)
        self.assertIn("学習記録を確認する", report)

    def test_no_scored_criteria(self):
        for value in ("対象外", "未確認"):
            for pair in self.q:
                pair[:] = [value, "理由"]
            ok, report = self.result()
            self.assertFalse(ok)
            self.assertIn("`lesson` — 保留", report)
            self.assertIn("**教材品質** 保留", report)
            self.assertNotIn("0/0", report)

    def test_failure_takes_priority_over_partial_results(self):
        self.q[0][:] = ["未確認", "資料を確認する"]
        self.data["checks"]["lesson"] = [["sample", "failed"]]
        self.assertIn("**動作検証** 失敗", self.result()[1])
        self.assertIn("`lesson` — 不合格", self.result()[1])
        self.data["checks"]["lesson"] = [["sample", "pending"]]
        self.assertIn("`lesson` — 一部未確認", self.result()[1])
        self.item["重大な問題"] = ["必須例の誤り"]
        self.assertIn("`lesson` — 不合格", self.result()[1])
        self.item["重大な問題"] = []
        for pair in self.f[:4]:
            pair[:] = [0, "根拠"]
        self.assertIn("`lesson` — 不合格", self.result()[1])

    def test_no_verification_record(self):
        self.data["checks"]["lesson"] = []
        ok, report = self.result()
        self.assertFalse(ok)
        self.assertIn("`lesson` — 保留", report)
        self.assertIn("**動作検証** 記録なし", report)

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

    def test_missing_run(self):
        with self.assertRaises(ValueError):
            score.evidence({}, None)
