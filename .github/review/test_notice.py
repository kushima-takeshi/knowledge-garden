from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import notice
import score


class NoticeTests(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.run = dict(id=42, event="pull_request", status="completed", conclusion="success",
                        path=".github/workflows/material-checks.yml", run_attempt=1,
                        head_sha=self.sha, repository={"id": 1},
                        pull_requests=[{"number": 7, "base": {"ref": "main", "sha": "base",
                                                              "repo": {"id": 1}}}])
        self.pr = dict(state="open", number=7, head={"sha": self.sha},
                       base={"sha": "base", "ref": "main"})
        self.comment = dict(user={"login": notice.AUTHOR, "type": "Bot"},
                            issue_url=f"https://api.github.com/repos/{notice.REPO}/issues/7",
                            body=notice.body(self.sha, 42, "success"))
        self.step = {"name": "教材を検証", "conclusion": "success"}
        self.saved = [{"name": "material-checks", "expired": False}]
        self.record = {"head": self.sha, "base": "base", "units": {"lesson": ["lesson.md"]},
                       "checks": {"lesson": [["sample", "ok"]]}}
        self.reviews = ""
        self.posts = []
        self.submissions = []
        self.login = notice.REPO.split("/")[0]
        self.review_url = f"https://github.com/{notice.REPO}/pull/7#pullrequestreview-123"
        self.existing = ""
        self.latest = self.run.copy()

        stub = patch("notice.gh", side_effect=self.gh)
        stub.start()
        self.addCleanup(stub.stop)

    def gh(self, cmd, path, *args, stdin=None):
        if (cmd, path) == ("repo", "view"):
            return notice.REPO
        if (cmd, path) == ("run", "view"):
            self.assertEqual(args[0], "42")
            return "verify\t教材を検証\tdate MATERIAL_CHECKS_V1 " + json.dumps(self.record)
        self.assertEqual(cmd, "api")
        if path == "user":
            return self.login
        if path == f"repos/{notice.REPO}/pulls/7/reviews":
            self.assertEqual(args, ("--method", "POST", "--input", "-"))
            submitted = json.loads(stdin)
            self.submissions.append(submitted)
            self.reviews = json.dumps([self.login, submitted["commit_id"],
                                       submitted["body"].splitlines()[0]])
            return json.dumps(dict(state="COMMENTED", commit_id=submitted["commit_id"],
                                   user={"login": self.login}, html_url=self.review_url))
        if path.endswith("/pulls/7/reviews?per_page=100"):
            return self.reviews
        if path.endswith("/jobs"):
            return json.dumps({"jobs": [{"name": "verify", "steps": [self.step]}]})
        if path.endswith("/artifacts"):
            return json.dumps({"artifacts": self.saved})
        if path.endswith("/pulls/7"):
            return json.dumps(self.pr)
        if path.endswith("/issues/comments/321"):
            return json.dumps(self.comment)
        if "material-checks.yml/runs?" in path:
            return json.dumps({"workflow_runs": [self.latest]})
        if path.endswith("/issues/7/comments?per_page=100"):
            return self.existing
        if path.endswith("/issues/7/comments"):
            self.posts.append(args[1].removeprefix("body="))
            return ""
        self.fail(path)

    def test_success_only_once_and_comment_validation(self):
        notice.notify(self.run)
        self.assertEqual(self.posts, [self.comment["body"]])
        self.assertEqual(notice.from_comment(7, 321), (self.pr, self.run))
        self.existing = json.dumps(self.posts[0])
        notice.notify(self.run)
        self.assertEqual(len(self.posts), 1)

    def test_failed_check_with_evidence(self):
        self.run["conclusion"] = self.step["conclusion"] = "failure"
        notice.notify(self.run)
        self.assertIn("失敗", self.posts[0])
        self.assertIn("material-review-ready", self.posts[0])

    def test_skipped_cancelled_or_missing_evidence(self):
        notice.notify(dict(self.run, event="push"))
        notice.notify(dict(self.run, conclusion="cancelled"))
        notice.notify(dict(self.run, path="another.yml"))
        notice.notify(dict(self.run, pull_requests=[]))
        self.step["conclusion"] = "skipped"
        notice.notify(self.run)
        self.step["conclusion"] = "failure"
        self.saved = []
        notice.notify(self.run)
        self.assertFalse(self.posts)

    def test_stale_or_closed(self):
        for update in ({"id": 43}, {"run_attempt": 2}, {"status": "in_progress"}):
            self.latest = dict(self.run, **update)
            notice.notify(self.run)
        self.latest = self.run
        self.pr["head"]["sha"] = "b" * 40
        notice.notify(self.run)
        self.assertIsNone(notice.from_comment(7, 321))
        self.pr["head"]["sha"] = self.sha
        self.pr["state"] = "closed"
        notice.notify(self.run)
        self.assertFalse(self.posts)

    def test_wrong_sender_pr_and_body(self):
        self.assertIsNone(notice.from_comment(8, 321))
        self.comment["user"]["login"] = "someone"
        self.assertIsNone(notice.from_comment(7, 321))
        self.comment["user"]["login"] = notice.AUTHOR
        self.comment["body"] += "\nextra"
        self.assertIsNone(notice.from_comment(7, 321))

    def invoke(self, *args, code=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = score.main([*args, "--comment-id", "321"])
        self.assertEqual(result, code, err.getvalue())
        return out.getvalue()

    def completed_sheet(self):
        sheet = json.loads(self.invoke("7"))
        self.assertEqual(sheet["評価"], "初回")
        sheet["担当モデルと版"] = "テスト"
        for axis in score.AXES:
            for group in sheet["教材"]["lesson"][axis].values():
                for pair in group.values():
                    pair[:] = [5, ""]
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "scores.json"
        path.write_text(json.dumps(sheet))
        return str(path)

    def test_notification_to_review(self):
        notice.notify(self.run)
        self.comment["body"] = self.posts[0]
        path = self.completed_sheet()
        result = json.loads(self.invoke("7", path))
        self.assertIn("合格", result["review"])
        self.assertFalse(self.submissions)
        self.assertEqual(self.invoke("7", path, "--post").strip(), self.review_url)
        self.assertEqual(self.invoke("7", path, "--post"), "")
        self.assertEqual(self.invoke("7"), "")
        self.assertEqual(self.submissions, [
            {"event": "COMMENT", "commit_id": self.sha, "body": result["review"]}])
        self.assertEqual(len(self.posts), 1)

    def test_post_requires_notice_and_scores(self):
        with redirect_stderr(StringIO()):
            self.assertEqual(score.main(["7", "scores.json", "--post"]), 2)
        self.assertEqual(self.invoke("7", "--post", code=2), "")
        self.assertEqual(self.invoke("record.json", "scores.json", "--post", code=2), "")
        self.comment["user"]["login"] = "someone"
        self.assertEqual(self.invoke("7", "scores.json", "--post"), "")
        self.assertFalse(self.submissions)

    def test_post_rejects_wrong_user_or_superseded_run(self):
        path = self.completed_sheet()
        with patch.object(self, "login", "another-user"):
            self.assertEqual(self.invoke("7", path, "--post", code=2), "")
        with patch("notice.latest_run", side_effect=[self.run, dict(self.run, run_attempt=2)]):
            self.assertEqual(self.invoke("7", path, "--post", code=2), "")
        self.assertFalse(self.submissions)

    def test_invalid_sheet_or_unsafe_body_is_not_posted(self):
        path = Path(self.completed_sheet())
        sheet = json.loads(path.read_text())
        for change in ({"head": "old"}, {"作成ツール": "@invalid"}, {"教材": {}}):
            path.write_text(json.dumps({**sheet, **change}))
            self.assertEqual(self.invoke("7", str(path), "--post", code=2), "")
        self.assertFalse(self.submissions)

    def test_review_response_must_match_target(self):
        response = dict(state="COMMENTED", user={"login": self.login},
                        html_url=self.review_url, commit_id="other")
        with patch("notice.gh", return_value=json.dumps(response)) as gh:
            with self.assertRaises(ValueError):
                score.post_review(dict(pr_number=7, commit_id=self.sha, review="テスト"))
            gh.assert_called_once()

    def test_post_failure_never_retries(self):
        path = self.completed_sheet()
        original = self.gh

        def lost_response(*args, **kwargs):
            response = original(*args, **kwargs)
            if "POST" in args:
                raise subprocess.CalledProcessError(1, "gh")
            return response

        with patch("notice.gh", side_effect=lost_response):
            self.assertEqual(self.invoke("7", path, "--post", code=2), "")
        self.assertEqual(self.invoke("7", path, "--post"), "")
        self.assertEqual(len(self.submissions), 1)

    def test_new_commit_gets_reassessment(self):
        self.reviews = json.dumps([notice.REPO.split("/")[0], "old", score.MARKER.format("old")])
        self.assertEqual(json.loads(self.invoke("7"))["評価"], "再評価")

    def test_wrong_or_outdated_notification(self):
        self.assertEqual(self.invoke("8"), "")
        self.latest["id"] = 43
        self.assertEqual(self.invoke("7"), "")
        self.latest["id"] = 42
        self.record["base"] = "stale"
        self.assertEqual(self.invoke("7", code=2), "")
        self.assertEqual(self.invoke("record.json", code=2), "")
