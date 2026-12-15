"""Repository-specific sample checks. Run only on disposable CI runners."""
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import time


def expect(actual, expected):
    if actual != expected:
        raise ValueError(f"期待値 {expected!r} / 実測 {actual!r}")


def go_samples(root, check):
    def go(*args, cwd=root):
        return sp.check_output(["go", *args], cwd=cwd, timeout=180, text=True)

    def examples():
        guide = (root / "GO_BEGINNER_GUIDE.md").read_text()
        first = re.search(r"期待結果：\s*```text\n(.*?)\n```", guide, re.S)
        if not first:
            raise NotImplementedError("初回の期待出力を確認できません")
        outputs = [go("run", "./" + str(p.relative_to(root))).strip()
                   for p in sorted(root.glob("cmd/[0-9]*"))]
        expect(len(outputs), 8)
        expect(outputs[0], first[1].strip())

    def practice():
        # Never overwrite the learner's own practice files.
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp) / "kit"
            shutil.copytree(root, kit)
            test = (kit / "answers/exercises_test.go").read_text()
            (kit / "practice/exercises_test.go").write_text(
                test.replace("package answers", "package practice", 1))
            result = go("test", "-count=1", "-v", "./practice", cwd=kit)
            expect(len(re.findall(r"^--- PASS: Test", result, re.M)), 5)

    check("Go 通常テスト・API", lambda: go("test", "-count=1", "./..."))
    check("Go サンプル8本と初回の期待出力", examples)
    check("Go 演習ファイルをコピーして5問をテスト", practice)


def transactions(cmd, blocks):
    # Keep A open while B attempts the conditional update.
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as a:
        def send(sql):
            a.stdin.write(sql + "\n")
            a.stdin.flush()

        send("\n".join(blocks[5:7]))
        with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as b:
            try:
                expect([a.stdout.readline().strip() for _ in range(6)],
                       ["BEGIN", "CREATE TABLE", "INSERT 0 1", "COMMIT", "BEGIN", "UPDATE 1"])
                b.stdin.write("\n".join(blocks[7:9]) + "\n")
                b.stdin.flush()
                expect(b.stdout.readline().strip(), "500")
                expect(b.stdout.readline().strip(), "BEGIN")
                query = ("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type='Lock' "
                         "AND query LIKE 'UPDATE public.pg_lab_balance%'")
                for _ in range(25):
                    if sp.check_output(cmd + ["-c", query], text=True, timeout=5).strip() == "1":
                        break
                    time.sleep(.1)
                else:
                    raise ValueError("接続Bが更新待ちになりません")
                send(blocks[9])
                output, _ = b.communicate(blocks[10], timeout=10)
                expect(output.splitlines(), ["UPDATE 0", "ROLLBACK", "400"])
                expect(b.returncode, 0)
                output, _ = a.communicate(blocks[11], timeout=10)
                expect(output.splitlines(), ["COMMIT", "DROP TABLE"])
                expect(a.returncode, 0)
            finally:
                for p in (b, a):
                    if p.poll() is None:
                        p.kill()


def postgres(path):
    blocks = re.findall(r"^```sql\n(.*?)\n```", path.read_text(), re.M | re.S)
    if not blocks:
        raise NotImplementedError("SQLブロックを確認できません")
    try:
        db = sp.check_output(["docker", "run", "--rm", "-d", "--network=none",
                              "-e", "POSTGRES_USER=learner", "-e", "POSTGRES_DB=study_lab",
                              "-e", "POSTGRES_HOST_AUTH_METHOD=trust", "postgres:16"],
                             text=True, timeout=150).strip()
    except sp.CalledProcessError as e:
        raise NotImplementedError("PostgreSQL を起動できません") from e
    try:
        prefix = ["docker", "exec", "-i", db]
        for _ in range(50):
            if sp.run(prefix + ["pg_isready", "-h", "127.0.0.1", "-U", "learner", "-d",
                                "study_lab"], stdout=sp.DEVNULL).returncode == 0:
                break
            time.sleep(.3)
        else:
            raise NotImplementedError("PostgreSQL 起動待ち")
        cmd = prefix + ["psql", "-XAt", "-U", "learner", "-d", "study_lab",
                        "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose"]
        constraints = path.name == "04-constraints.md"
        transfers = path.name == "05-transactions.md"
        flags = ["-v", "ON_ERROR_STOP=0"] if constraints else []
        r = sp.run(cmd + flags, input="\n".join(blocks[:5] if transfers else blocks),
                   capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise ValueError(r.stderr)
        if constraints:
            expect(re.findall(r"ERROR:  (.....):", r.stderr),
                   ["23514", "23503", "23505", "23505", "23502"])
        if transfers:
            if len(blocks) != 12:
                raise NotImplementedError("2接続の実行順を確認してください")
            expect([s for s in r.stdout.splitlines() if "|" in s],
                   ["1|400", "2|200", "1|400", "2|300", "1|500", "2|200", "1|400", "2|300"])
            transactions(cmd, blocks)
        if path.name == "03-left-join.md":
            expect(r.stdout.splitlines()[-3:], ["青木|2|400", "森|1|500", "林|0|0"])
    finally:
        sp.run(["docker", "stop", "-t", "1", db], check=True, stdout=sp.DEVNULL)


def run_samples(key, paths, check):
    if key == "go/beginner-kit":
        go_samples(Path(key), check)
    elif key.startswith("postgresql/catchup/lessons/") or key == "postgresql/catchup/review.md":
        check("PostgreSQL 16 で SQL を実行", lambda: postgres(Path(key)))
    elif key == "postgresql/catchup":
        for lesson in sorted(Path(key, "lessons").glob("*.md")):
            check(lesson.name, lambda p=lesson: postgres(p))
