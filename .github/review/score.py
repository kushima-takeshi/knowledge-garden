"""Prepare a worksheet or report. Publish a verified COMMENT only with --post."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import notice

MARKER = "<!-- knowledge-garden:material-review:{} -->"
REVIEWER = notice.REPO.split("/")[0]
RUBRIC = Path(__file__).resolve().parents[2] / "docs/material-review.md"
AXES = ("教材品質", "個人適合性")
VERSION = "v0.2"


def rubric():
    doc = RUBRIC.read_text()
    if f"基準 {VERSION}（" not in doc:
        raise ValueError("基準の版を確認してください")
    result = {}
    for axis in AXES:
        section = doc.split("### " + axis + "\n", 1)[1].split("\n#", 1)[0]
        groups = {}
        for row in section.splitlines():
            if row.startswith("| ") and not row.startswith("| 項目"):
                _, name, points, criteria, _ = row.split("|")
                groups[name.strip()] = criteria.strip().split("／")
                if int(points) != 5 * len(groups[name.strip()]):
                    raise ValueError("基準表の配点が一致しません")
        if sum(map(len, groups.values())) != 20:
            raise ValueError("基準表の観点数を確認してください")
        result[axis] = groups
    return result


def history(pr):
    # Read identifiers only. Earlier scores must not influence the new assessment.
    rows = notice.gh("api", f"repos/{notice.REPO}/pulls/{pr}/reviews?per_page=100", "--paginate",
                     "--jq", '.[] | select(.state=="COMMENTED") | '
                     '[.user.login,.commit_id,(.body | split("\\n")[0])] | @json')
    result = []
    for line in rows.splitlines():
        login, sha, first = json.loads(line)
        if login == REVIEWER and first == MARKER.format(sha):
            result.append(sha)
    return result


def run_record(run_id):
    # A GitHub-hosted runner log and a downloadable artifact carry the same JSON.
    try:
        log = notice.gh("run", "view", str(run_id), "--repo", notice.REPO, "--log")
    except subprocess.CalledProcessError:
        log = ""
    marker = " MATERIAL_CHECKS_V1 "
    records = [line.split(marker, 1)[1] for line in log.splitlines()
               if "\t教材を検証\t" in line and marker in line]
    if len(records) > 1:
        raise ValueError("検証結果が重複しています")
    if records:
        return json.loads(records[0])
    with tempfile.TemporaryDirectory() as folder:
        # Some CLI versions include a temporary signed URL in error output.
        subprocess.run(["gh", "run", "download", str(run_id), "--repo", notice.REPO,
                        "-n", "material-checks", "-D", folder],
                       check=True, stderr=subprocess.DEVNULL)
        return json.loads((Path(folder) / "material-checks.json").read_text())


def evidence(info, run):
    if not run or run["status"] != "completed" or run["conclusion"] not in ("success", "failure"):
        raise ValueError("最新の検証が完了していません")
    data = run_record(run["id"])
    if data["head"] != info["head"]["sha"] or data["base"] != info["base"]["sha"]:
        raise ValueError("PR と検証対象の版が異なります。最新の main を取り込んでください")
    if run["conclusion"] == "failure" and all(
            s == "ok" for rows in data["checks"].values() for _, s in rows):
        raise ValueError("Actions 失敗の原因を確認してください")
    return data


def template(data):
    groups = rubric()
    return {"head": data["head"], "base": data["base"], "基準": VERSION,
            "担当モデルと版": "", "作成ツール": "不明", "評価": "初回", "前回との差": "",
            "教材": {key: {"重大な問題": [], **{
                axis: {name: {q: [None, ""] for q in questions}
                       for name, questions in rows.items()} for axis, rows in groups.items()
            }} for key in data["units"]}}


def grade(groups, answers):
    if answers.keys() != groups.keys():
        raise ValueError("採点項目が一致しません")
    score = maximum = 0
    breakdown, notes, unverified = [], [], []
    for name, questions in groups.items():
        if set(answers[name]) != set(questions):
            raise ValueError(f"{name} の観点が一致しません")
        subtotal = possible = 0
        for q in questions:
            value, reason = answers[name][q]
            if not isinstance(reason, str) or (value != 5 and not reason.strip()):
                raise ValueError(f"{q} の根拠が必要です")
            if value == "未確認":
                unverified.append(f"- {name}「{q}」{reason}")
                continue
            elif value == "対象外":
                pass
            elif type(value) is int and 0 <= value <= 5:
                subtotal += value
                possible += 5
            else:
                raise ValueError(f"{q} の点数が不正です")
            if value != 5:
                notes.append(f"- {name}「{q}」({value}) {reason}")
        if possible:
            breakdown.append(f"{name} {subtotal}/{possible}")
        score += subtotal
        maximum += possible
    if unverified:
        notes.extend(["", "**未確認事項と確認方法**", "", *unverified])
    if not maximum:
        reason = "確認済みの観点なし" if unverified else "全観点が対象外"
        return "保留", [f"保留（{reason}）", *notes]
    points = f"{score}/{maximum} → {100 * score / maximum:.2f}点"
    if unverified:
        checked = maximum // 5
        return "暫定", [f"暫定 {points}（確認済み {checked}/{checked + len(unverified)} 観点）",
                      " ・ ".join(breakdown), *notes]
    # Integer comparisons keep display rounding out of the decision.
    status = next(label for limit, label in [(95, "優良"), (85, "合格"), (70, "要改善"), (0, "要修正")]
                  if score * 100 >= limit * maximum)
    return status, [f"{points}（{status}）", " ・ ".join(breakdown), *notes]


def render(data, review):
    if any(review[k] != data[k] for k in ("head", "base")) or review["基準"] != VERSION:
        raise ValueError("対象コミットまたは基準が一致しません")
    if not data["units"] or data["units"].keys() != data["checks"].keys() or (
            review["教材"].keys() != data["units"].keys()):
        raise ValueError("教材と検証結果・採点対象が一致しません")
    if not review["担当モデルと版"].strip() or review["評価"] not in ("初回", "再評価"):
        raise ValueError("レビュー担当と評価の種類を確認してください")
    if review["評価"] == "再評価" and not review["前回との差"].strip():
        raise ValueError("前回との差分を記入してください")
    lines = [f"## 教材レビュー {review['評価']} ・ {VERSION} ・ `{data['head']}`",
             f"担当 {review['担当モデルと版']} ／ 作成 {review['作成ツール']}", review["前回との差"]]
    passed = True
    groups = rubric()
    for key, item in review["教材"].items():
        tests = data["checks"][key]
        issues = item["重大な問題"]
        if not isinstance(issues, list) or not all(isinstance(x, str) and x.strip() for x in issues):
            raise ValueError("重大な問題は文字列のリストで記入してください")
        if any(s == "failed" for _, s in tests):
            verification = "失敗"
        elif not tests:
            verification = "記録なし"
        elif any(s != "ok" for _, s in tests) or any(
                value == "未確認" for value, _ in item["教材品質"]["再現性"].values()):
            verification = "一部未確認"
        else:
            verification = "実施分は成功"
        details = [f"**動作検証** {verification}", ""]
        details.extend(f"- 検証 {name} — {s}" for name, s in tests)
        details.extend("- 重大な問題 " + s for s in issues)
        statuses = set()
        for axis in AXES:
            status, body = grade(groups[axis], item[axis])
            statuses.add(status)
            details.extend(["", f"**{axis}** " + body[0], "", *body[1:]])
        if issues or verification == "失敗" or statuses & {"要改善", "要修正"}:
            result = "不合格"
        elif not tests or "保留" in statuses:
            result = "保留"
        elif verification == "一部未確認" or "暫定" in statuses:
            result = "一部未確認"
        else:
            result = "合格"
        passed &= result == "合格"
        lines.extend(["", f"### `{key}` — {result}", "", *details])
    return passed, "\n".join(lines)


def payload(pr, data, review):
    _, report = render(data, review)
    sha = data["head"]
    prior = history(pr)
    if sha in prior:
        raise ValueError("投稿済み")
    if review["評価"] != ("再評価" if prior else "初回"):
        raise ValueError("過去のレビューと評価の種類が一致しません")
    # The artifact and paths originate in the PR. Never relay executable markup or mentions.
    if len(report) > 64000 or re.search(r"@|<|https?://|!\[|\]\s*\(", report, re.I):
        raise ValueError("公開前に本文の長さ・メンション・リンク・HTML を確認してください")
    info = notice.pr_info(pr)
    if info["head"]["sha"] != sha or info["base"]["sha"] != data["base"]:
        raise ValueError("投稿前に対象コミットが変わりました")
    return {"repo_full_name": notice.REPO, "pr_number": int(pr), "commit_id": sha,
            "action": "COMMENT", "review": MARKER.format(sha) + "\n" + report}


def post_review(result):
    pr, sha = result["pr_number"], result["commit_id"]
    request = {"commit_id": sha, "event": "COMMENT", "body": result["review"]}
    # Keep the review out of command arguments. Never retry an ambiguous write.
    try:
        response = json.loads(notice.gh(
            "api", f"repos/{notice.REPO}/pulls/{pr}/reviews", "--method", "POST",
            "--input", "-", stdin=json.dumps(request, ensure_ascii=False)))
        if (response["state"] == "COMMENTED" and response["commit_id"] == sha
                and response["user"]["login"] == REVIEWER and response["html_url"]):
            return response["html_url"]
    except (subprocess.CalledProcessError, OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("投稿結果を確認できません。再実行前に PR の履歴を確認してください") from exc
    raise ValueError("投稿結果が対象レビューと一致しません。PR の履歴を確認してください")


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("source", help="PR番号または動作確認用の検証結果JSON")
    parser.add_argument("scores", type=Path, nargs="?")
    parser.add_argument("--comment-id", type=int, help="完了通知を照合して採点用紙または投稿用 JSON を作成")
    parser.add_argument("--post", action="store_true", help="集計後に対象コミットへ COMMENT を投稿する")
    args = parser.parse_args(argv)
    try:
        if args.post and (args.comment_id is None or not args.scores):
            raise ValueError("--post には PR 番号、記入済みの採点用紙、--comment-id が必要です")
        prior = []
        if args.comment_id is not None:
            if not args.source.isdecimal():
                raise ValueError("通知された PR 番号が必要です")
            pr = int(args.source)
            repo = notice.gh("repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner")
            if repo.strip() != notice.REPO:
                raise ValueError("対象リポジトリが違います")
            target = notice.from_comment(pr, args.comment_id)
            if not target:
                return 0
            info, run = target
            prior = history(pr)
            if info["head"]["sha"] in prior:
                return 0
            data = evidence(info, run)
        elif args.source.isdecimal():
            info = notice.pr_info(args.source)
            data = evidence(info, notice.latest_run(info))
        else:
            data = json.loads(Path(args.source).read_text())

        if not args.scores:
            sheet = template(data)
            if prior:
                sheet["評価"] = "再評価"
            print(json.dumps(sheet, ensure_ascii=False, indent=2))
            print(json.dumps(data, ensure_ascii=False, indent=2), file=sys.stderr)
            return 0

        review = json.loads(args.scores.read_text())
        if args.comment_id is not None:
            if args.post:
                if notice.gh("api", "user", "--jq", ".login").strip() != REVIEWER:
                    raise ValueError("投稿者が採点履歴の確認対象と一致しません")
                if not notice.current(info, run):
                    raise ValueError("検証結果が更新されました")
            result = payload(pr, data, review)
            print(post_review(result) if args.post else json.dumps(result, ensure_ascii=False))
            return 0
        passed, report = render(data, review)
        print(report)
        return 0 if passed else 1
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError,
            subprocess.CalledProcessError) as exc:
        print("保留", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
