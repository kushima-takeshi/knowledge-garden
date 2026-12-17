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


def cicd_go_samples(root, check, include_failures=False):
    sample = root / "sample"

    def run(cmd, cwd=sample):
        return sp.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=180)

    def normal():
        readme = (root / "README.md").read_text()
        expected = re.search(r"期待する結果の例：\s*```text\n(.*?)\n```", readme, re.S)
        if not expected:
            raise NotImplementedError("README.md の期待結果を確認できません")
        fmt = run(["gofmt", "-l", "."])
        expect(fmt.returncode, 0)
        expect(fmt.stdout.strip(), "")
        vet = run(["go", "vet", "./..."])
        expect(vet.returncode, 0)
        test = run(["go", "test", "-count=1", "-v", "./..."])
        expect(test.returncode, 0)
        if "--- PASS: TestCalcTaxIncluded" not in test.stdout:
            raise ValueError("TestCalcTaxIncluded が PASS していません")
        with tempfile.TemporaryDirectory() as tmp:
            bin_path = Path(tmp) / "app"
            build = run(["go", "build", "-o", str(bin_path), "."])
            expect(build.returncode, 0)
            out = sp.check_output([str(bin_path)], timeout=30, text=True).strip()
            expect(out, expected[1].strip())

    def failures():
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "sample"
            shutil.copytree(sample, work)

            # 1. Lint failure (%d -> %s): go build succeeds, go vet fails
            main_go = work / "main.go"
            orig_main = main_go.read_text()
            main_go.write_text(orig_main.replace("%d円", "%s円", 1))
            bin_path = Path(tmp) / "app-lint"
            expect(run(["go", "build", "-o", str(bin_path), "."], cwd=work).returncode, 0)
            vet = run(["go", "vet", "./..."], cwd=work)
            if vet.returncode == 0:
                raise ValueError("意図的な Lint 違反で go vet が失敗しませんでした")
            main_go.write_text(orig_main)

            # 2. Test failure (+ -> -): go vet succeeds, go test fails with 900; want 1100
            price_go = work / "price.go"
            orig_price = price_go.read_text()
            price_go.write_text(orig_price.replace("price +", "price -", 1))
            expect(run(["go", "vet", "./..."], cwd=work).returncode, 0)
            test = run(["go", "test", "-count=1", "-v", "./..."], cwd=work)
            if test.returncode == 0 or "900; want 1100" not in test.stdout:
                raise ValueError("意図的な計算ミスで期待するテスト失敗になりませんでした")
            price_go.write_text(orig_price)

            # 3. Format mismatch: gofmt -l reports price.go with exit 0, gofmt -w fixes it
            price_go.write_text(orig_price.replace("\treturn", " return", 1))
            fmt_before = run(["gofmt", "-l", "."], cwd=work)
            expect(fmt_before.returncode, 0)
            expect(fmt_before.stdout.strip(), "price.go")
            expect(run(["gofmt", "-w", "."], cwd=work).returncode, 0)
            fmt_after = run(["gofmt", "-l", "."], cwd=work)
            expect(fmt_after.returncode, 0)
            expect(fmt_after.stdout.strip(), "")

    check("Go サンプルの整形・Lint・テスト・ビルドと期待出力", normal)
    if include_failures:
        check("第1回の意図的な失敗実験（Lint・テスト・整形）", failures)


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
    elif key == "cicd/basics":
        cicd_go_samples(Path(key), check, include_failures=False)
    elif key == "cicd/basics/lessons/01-local-checks.md":
        cicd_go_samples(Path("cicd/basics"), check, include_failures=True)
    elif key.startswith("postgresql/catchup/lessons/") or key == "postgresql/catchup/review.md":
        check("PostgreSQL 16 で SQL を実行", lambda: postgres(Path(key)))
    elif key == "postgresql/catchup":
        for lesson in sorted(Path(key, "lessons").glob("*.md")):
            check(lesson.name, lambda p=lesson: postgres(p))
