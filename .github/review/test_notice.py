import json
import unittest
from unittest.mock import patch

import notice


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
        self.posts = []
        self.existing = ""
        self.latest = self.run.copy()

        stub = patch("score.gh", side_effect=self.gh)
        stub.start()
        self.addCleanup(stub.stop)

    def gh(self, cmd, path, *args):
        self.assertEqual(cmd, "api")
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
        self.assertEqual(notice.from_comment(7, 321), self.sha)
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
