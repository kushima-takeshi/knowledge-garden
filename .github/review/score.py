"""Print an empty review or render a completed review. Never post or merge."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

RUBRIC = Path(__file__).resolve().parents[2] / "docs/material-review.md"
AXES = ("教材品質", "個人適合性")
VERSION = "v0.1"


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


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def pr_info(pr):
    if not str(pr).isdecimal():
        raise ValueError("PR 番号が必要です")
    info = json.loads(gh("api", f"repos/{{owner}}/{{repo}}/pulls/{pr}"))
    if info["state"] != "open" or info["base"]["ref"] != "main" or info["number"] != int(pr):
        raise ValueError("対象は main 向けの開いている PR に限ります")
    return info


def latest_run(info):
    path = ("repos/{owner}/{repo}/actions/workflows/material-checks.yml/runs"
            f"?event=pull_request&head_sha={info['head']['sha']}&per_page=100")
    runs = json.loads(gh("api", path))["workflow_runs"]
    return next((r for r in runs if any(p["number"] == info["number"]
                                        for p in r["pull_requests"])), None)


def run_record(run_id):
    # A GitHub-hosted runner log and a downloadable artifact carry the same JSON.
    try:
        log = gh("run", "view", str(run_id), "--log")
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
        subprocess.run(["gh", "run", "download", str(run_id), "-n", "material-checks", "-D", folder],
                       check=True, stderr=subprocess.DEVNULL)
        return json.loads((Path(folder) / "material-checks.json").read_text())


def evidence(pr):
    info = pr_info(pr)
    run = latest_run(info)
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
    pending = False
    breakdown, notes = [], []
    for name, questions in groups.items():
        if set(answers[name]) != set(questions):
            raise ValueError(f"{name} の観点が一致しません")
        subtotal = possible = 0
        for q in questions:
            value, reason = answers[name][q]
            if not isinstance(reason, str) or (value != 5 and not reason.strip()):
                raise ValueError(f"{q} の根拠が必要です")
            if value == "未確認":
                pending = True
            elif value == "対象外":
                pass
            elif type(value) is int and 0 <= value <= 5:
                subtotal += value
                possible += 5
            else:
                raise ValueError(f"{q} の点数が不正です")
            if value != 5:
                notes.append(f"- {name}「{q}」({value}) {reason}")
        breakdown.append(f"{name} {subtotal}/{possible}")
        score += subtotal
        maximum += possible
    if pending or not maximum:
        return "保留", ["保留（未確認または全観点が対象外）", *notes]
    # Integer comparisons keep display rounding out of the decision.
    status = next(label for limit, label in [(95, "優良"), (85, "合格"), (70, "要改善"), (0, "要修正")]
                  if score * 100 >= limit * maximum)
    return status, [f"{score}/{maximum} → {100 * score / maximum:.2f}点（{status}）",
                    " ・ ".join(breakdown), *notes]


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
        failed = bool(issues) or any(s == "failed" for _, s in tests)
        pending = not tests or any(s not in ("ok", "failed") for _, s in tests)
        details = [f"- 検証 {name} — {s}" for name, s in tests]
        details.extend("- 重大な問題 " + s for s in issues)
        for axis in AXES:
            status, body = grade(groups[axis], item[axis])
            failed |= status in ("要改善", "要修正")
            pending |= status == "保留"
            details.extend(["", f"**{axis}** " + body[0], "", *body[1:]])
        result = "不合格" if failed else "保留" if pending else "合格"
        passed &= result == "合格"
        lines.extend(["", f"### `{key}` — {result}", "", *details])
    return passed, "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", help="PR番号または動作確認用の検証結果JSON")
    parser.add_argument("scores", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        data = evidence(args.source) if args.source.isdecimal() else json.loads(Path(args.source).read_text())
        if not args.scores:
            print(json.dumps(template(data), ensure_ascii=False, indent=2))
            print(json.dumps(data, ensure_ascii=False, indent=2), file=sys.stderr)
            return 0
        passed, report = render(data, json.loads(args.scores.read_text()))
        print(report)
        return 0 if passed else 1
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError,
            subprocess.CalledProcessError) as exc:
        print("保留", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
