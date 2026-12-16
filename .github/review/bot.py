"""Find unreviewed material and prepare a commit-bound GitHub COMMENT for Dot."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import score
from notice import REPO, from_comment

MARKER = "<!-- knowledge-garden:material-review:{} -->"


def history(pr):
    # Read identifiers only. Earlier scores must not influence the new assessment.
    rows = score.gh("api", f"repos/{REPO}/pulls/{pr}/reviews?per_page=100", "--paginate",
                    "--jq", '.[] | select(.state=="COMMENTED") | '
                    '[.user.login,.commit_id,(.body | split("\\n")[0])] | @json')
    result = []
    for line in rows.splitlines():
        login, sha, first = json.loads(line)
        if login == REPO.split("/")[0] and first == MARKER.format(sha):
            result.append(sha)
    return result


def pending():
    numbers = score.gh("api", f"repos/{REPO}/pulls?base=main&state=open&per_page=100",
                       "--paginate", "--jq", ".[].number")
    for pr in numbers.splitlines():
        info = score.pr_info(pr)
        head = info["head"]["sha"]
        if head in history(pr):
            continue
        run = score.latest_run(info)
        if not run or run["status"] != "completed" or run["conclusion"] not in ("success", "failure"):
            continue
        jobs = json.loads(score.gh("api", f"repos/{REPO}/actions/runs/{run['id']}/jobs"))["jobs"]
        steps = [s["conclusion"] for job in jobs for s in job["steps"] if s["name"] == "教材を検証"]
        if steps == ["skipped"] and run["conclusion"] == "success":
            continue
        if steps not in (["success"], ["failure"]):
            print(f"PR #{pr} 検証処理を確認してください", file=sys.stderr)
            continue
        print(f"{pr} {head}")


def payload(pr, review):
    data = score.evidence(pr)
    _, report = score.render(data, review)
    sha = data["head"]
    prior = history(pr)
    if sha in prior:
        raise ValueError("投稿済み")
    if review["評価"] != ("再評価" if prior else "初回"):
        raise ValueError("過去のレビューと評価の種類が一致しません")
    # The artifact and paths originate in the PR. Never relay executable markup or mentions.
    if len(report) > 64000 or re.search(r"@|<|https?://|!\[|\]\s*\(", report, re.I):
        raise ValueError("公開前に本文の長さ・メンション・リンク・HTML を確認してください")
    info = score.pr_info(pr)
    if info["head"]["sha"] != sha or info["base"]["sha"] != data["base"]:
        raise ValueError("投稿前に対象コミットが変わりました")
    return {"repo_full_name": REPO, "pr_number": int(pr), "commit_id": sha,
            "action": "COMMENT", "review": MARKER.format(sha) + "\n" + report}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pr", nargs="?", type=int)
    parser.add_argument("scores", nargs="?", type=Path)
    parser.add_argument("--comment-id", type=int, help="検証完了コメントの GitHub ID")
    args = parser.parse_args()
    try:
        if score.gh("repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner").strip() != REPO:
            raise ValueError("対象リポジトリが違います")
        review = json.loads(args.scores.read_text()) if args.scores is not None else None
        if args.comment_id is not None:
            if args.pr is None:
                raise ValueError("通知された PR 番号が必要です")
            sha = from_comment(args.pr, args.comment_id)
            if not sha or sha in history(args.pr):
                return 0
            if args.scores is None:
                print(f"{args.pr} {sha}")
                return 0
            if review["head"] != sha:
                raise ValueError("コメントと採点対象が一致しません")
        if args.pr is None:
            pending()
        elif args.scores is None:
            print(json.dumps(history(args.pr)))
        else:
            print(json.dumps(payload(str(args.pr), review), ensure_ascii=False))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError,
            subprocess.CalledProcessError) as exc:
        print("投稿保留", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
