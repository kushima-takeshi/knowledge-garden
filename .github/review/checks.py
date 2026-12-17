"""Collect only changes relevant to study material, then verify each unit."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from samples import run_samples

ROOT = Path.cwd()
TEMP = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
SKIP = {".github", "docs", "skills", "learning-log"}


def git(*args):
    return subprocess.check_output(["git", *args]).decode().rstrip("\n")


def unit(path):
    parts = Path(path).parts
    if parts[0] in SKIP or len(parts) < 2 or parts[-1] == "LEARNING-NOTES.md":
        return None
    if len(parts) >= 3 and (parts[-2] in ("lessons", "topics") or parts[-1] == "review.md"):
        return path
    return "/".join(parts[:2])


def checklist_only(old, new):
    def normalize(s):
        return re.sub(r"^([ \t]*[-*] )\[[xX ]\](?= )", r"\1[]", s, flags=re.M)
    return normalize(old) == normalize(new)


def scope(base):
    head = git("rev-parse", "HEAD")
    start = git("merge-base", base, head)
    changes = git("diff", "--name-only", "--no-renames", "-z", start, head).split("\0")
    groups = {}
    for path in filter(None, changes):
        key = unit(path)
        if not key:
            continue
        if path.endswith("/README.md") and Path(path).is_file():
            if subprocess.run(["git", "cat-file", "-e", f"{start}:{path}"],
                              stderr=subprocess.DEVNULL).returncode == 0:
                if checklist_only(git("show", f"{start}:{path}"), git("show", f"{head}:{path}")):
                    continue
        groups.setdefault(key, []).append(path)
    return {"head": head, "base": base, "units": groups}


def markdown(path):
    body = path.read_text()
    if len(re.findall(r"^```", body, re.M)) % 2 or body.count("<details>") != body.count("</details>"):
        raise ValueError(f"{path} コードブロックまたは折り畳みが閉じていません")
    body = re.sub(r"^```.*?^```\s*$", "", body, flags=re.M | re.S)
    for target in re.findall(r"\]\(([^)\n]+)\)", body):
        url = urlsplit(target.split(" ")[0])
        if url.scheme or url.netloc or not url.path:
            continue
        dest = (path.parent / unquote(url.path)).resolve()
        if not dest.is_relative_to(ROOT) or not dest.exists():
            raise ValueError(f"{path} 相対リンク先がありません {url.path}")


def verify(key, paths):
    results = []
    def check(label, fn):
        print(label, flush=True)
        try:
            fn()
            status = "ok"
        except (FileNotFoundError, subprocess.TimeoutExpired, NotImplementedError) as exc:
            status = "pending"
            print(exc)
        except (subprocess.CalledProcessError, ValueError) as exc:
            status = "failed"
            print(exc)
        results.append([label, status])

    def links():
        root = Path(*Path(key).parts[:2])
        if not root.exists():
            raise NotImplementedError("削除後の参照元を確認してください")
        for path in root.rglob("*.md") if root.is_dir() else [root]:
            if path.suffix == ".md":
                markdown(path)
        markdown(Path("README.md"))

    check("Markdown と相対リンク", links)
    run_samples(key, paths, check)
    return results


def summary(text):
    print(text)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            print(text, file=f)


def main():
    plan = TEMP / "material-scope.json"
    if sys.argv[1] == "scope":
        data = scope(sys.argv[2])
        groups = data["units"]
        plan.write_text(json.dumps(data))
        if "GITHUB_OUTPUT" in os.environ:
            needs_go = "go/beginner-kit" in groups or any(
                k in ("cicd/basics", "cicd/basics/lessons/01-local-checks.md")
                for k in groups
            )
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                print("material=" + str(bool(groups)).lower(), file=f)
                print("go=" + str(needs_go).lower(), file=f)
        summary(f"対象教材 {len(groups)} 件" if groups else "教材の変更なし。採点は不要です。")
        return
    if sys.argv[1] != "verify":
        raise SystemExit("checks.py scope BASE / checks.py verify")
    data = json.loads(plan.read_text())
    if git("rev-parse", "HEAD") != data["head"]:
        raise SystemExit("対象コミットが変わりました")
    data["checks"] = {key: verify(key, files) for key, files in data["units"].items()}
    (TEMP / "material-checks.json").write_text(json.dumps(data, ensure_ascii=False, indent=2))
    # Also expose a machine-readable record when artifact storage is unreachable.
    print("MATERIAL_CHECKS_V1 " + json.dumps(data, separators=(",", ":")))
    summary(f"## 自動採点待ち · {data['head'][:12]}\n\n検証結果は material-checks に保存。")
    for key, checks in data["checks"].items():
        for label, status in checks:
            summary(f"- `{key}` {label} — {status}")
    if any(s != "ok" for checks in data["checks"].values() for _, s in checks):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
