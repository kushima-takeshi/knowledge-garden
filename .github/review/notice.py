"""Signal a completed material check using only GitHub metadata from the run."""
import json
import os
from pathlib import Path
import re

import score

REPO = "kushima-takeshi/knowledge-garden"
AUTHOR = "github-actions[bot]"
SIGNAL = "material-review-ready"


def body(sha, run_id, result):
    status = "✅ 成功" if result == "success" else "⚠️ 失敗または未確認"
    return (f"### 教材の動作検証が完了しました\n\n"
            f"検証結果　{status}　[実行ログ](https://github.com/{REPO}/actions/runs/{run_id})\n\n"
            f"対象コミット　`{sha}`\n\n`{SIGNAL}`")


def verified_result(run):
    if (run["event"] != "pull_request" or run["path"] != ".github/workflows/material-checks.yml"
            or run["status"] != "completed" or run["conclusion"] not in ("success", "failure")
            or not re.fullmatch("[0-9a-f]{40}", run["head_sha"])):
        return None
    path = f"repos/{REPO}/actions/runs/{int(run['id'])}"
    jobs = json.loads(score.gh("api", path + "/jobs"))["jobs"]
    checks = [s["conclusion"] for job in jobs if job["name"] == "verify"
              for s in job["steps"] if s["name"] == "教材を検証"]
    if checks not in (["success"], ["failure"]):
        return None
    artifacts = json.loads(score.gh("api", path + "/artifacts"))["artifacts"]
    if not any(a["name"] == "material-checks" and not a["expired"] for a in artifacts):
        return None
    return checks[0]


def current(info, run):
    if (info["state"] != "open" or info["base"]["ref"] != "main"
            or info["head"]["sha"] != run["head_sha"]):
        return False
    latest = score.latest_run(info)
    return bool(latest and latest["id"] == run["id"]
                and latest["run_attempt"] == run["run_attempt"]
                and latest["status"] == "completed")


def already_sent(pr, sha):
    rows = score.gh("api", f"repos/{REPO}/issues/{pr}/comments?per_page=100", "--paginate",
                    "--jq", '.[] | select(.user.login == "github-actions[bot]") | .body | @json')
    return any(f"`{SIGNAL}`" in row and f"`{sha}`" in row for row in rows.splitlines())


def notify(run):
    result = verified_result(run)
    if not result:
        return
    for ref in run["pull_requests"]:
        if ref["base"]["ref"] != "main" or ref["base"]["repo"]["id"] != run["repository"]["id"]:
            continue
        pr = int(ref["number"])
        sha = run["head_sha"]
        if already_sent(pr, sha):
            continue
        info = json.loads(score.gh("api", f"repos/{REPO}/pulls/{pr}"))
        if info["base"]["sha"] != ref["base"]["sha"] or not current(info, run):
            continue
        score.gh("api", f"repos/{REPO}/issues/{pr}/comments",
                 "-f", "body=" + body(sha, int(run["id"]), result), "--silent")


def from_comment(pr, comment_id):
    """Verify the notification against the live PR before invoking the reviewer."""
    comment = json.loads(score.gh("api", f"repos/{REPO}/issues/comments/{int(comment_id)}"))
    if (comment["user"]["login"] != AUTHOR or comment["user"]["type"] != "Bot"
            or comment["issue_url"] != f"https://api.github.com/repos/{REPO}/issues/{int(pr)}"
            or f"`{SIGNAL}`" not in comment["body"]):
        return None
    info = score.pr_info(pr)
    run = score.latest_run(info)
    if not run or run["head_sha"] != info["head"]["sha"]:
        return None
    result = verified_result(run)
    if result and comment["body"] == body(run["head_sha"], run["id"], result):
        return run["head_sha"]
    return None


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    if os.environ["GITHUB_EVENT_NAME"] == "workflow_run" and event["repository"]["full_name"] == REPO:
        notify(event["workflow_run"])
