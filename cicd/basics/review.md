# 確認問題・エラー対処・公式資料

このページでは、第1回〜第5回の内容を別のケースで確かめます。各問題はこのページだけで解けます。

## 1. 確認問題

### 問題 1：静的解析（Lint）とテスト本体の役割分担

Go のプログラムで、次の 2 つのミスはそれぞれ「**静的解析（実行前のコード診断）**」と「**テスト本体（実行時の結果検証）**」のどちらの役割で見つかりますか？

- A：`fmt.Printf("合計: %d円", "1000")` のように、数値用の `%d` に文字列を渡してしまった。
- B：割引計算で「10%引き」にするつもりが、`price - price * 20 / 100` と書いて「20%引き」になってしまった。

<details>
<summary>ヒント</summary>

「入力値と期待値を用意して、実際の計算結果と比べる必要があるのはどちらか」を考えてみてください。

</details>

<details>
<summary>答え合わせ</summary>

- **A は静的解析（Lint：`go vet` など）** の役割です。書式指定と型の食い違いは、実行しなくてもコードを読めば機械的に検出できます。
- **B はテスト本体（`Test...` 関数）** の役割です。コードの書き方自体は文法も型も正しいため静的解析は通り抜けますが、期待する計算結果と比べるテストで気づけます。

※ **Go 特有の補足（予想と実際の違い）**：実は Go では `go test` を実行すると、テスト本体を動かす直前に標準で一部の `vet` 検査（`printf` チェックなど）も自動で走ります。そのため A のミスがある状態で `go test` を打つと、テスト関数の失敗ではなく**テスト開始前の vet 診断**で止まります。ログの見た目は次のように違います。

```text
# A のとき（テスト開始前の静的解析による停止）
./main.go:7:2: fmt.Printf format %d has arg "1000" of wrong type string
FAIL	example.com/cicd-practice [build failed]

# B のとき（テスト本体を実行したあとの期待値不一致）
--- FAIL: TestCalcDiscount (0.00s)
    price_test.go:10: got 800; want 900
FAIL
```

</details>

### 問題 2：GitHub Actions の YAML を読む

次のワークフローファイルを見て、3 つの質問に答えてください。

```yaml
name: Sample Pipeline

on:
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with:
          go-version: '1.22'
      - run: go vet ./...

  test:
    needs: lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with:
          go-version: '1.22'
      - run: go test ./...
```

1. このワークフローは、いつ動きますか？
2. `lint` ジョブが失敗した場合、`test` ジョブは実行されますか？
3. `test` ジョブに `actions/checkout@v4` がもう一度書いてあるのはなぜですか？

<details>
<summary>ヒント</summary>

`needs: lint` でつながっている 2 つのジョブは、同じ仮想マシンを使い回すのか、それともジョブごとに別のマシンが立ち上がるのかを思い出してください。

</details>

<details>
<summary>答え合わせ</summary>

1. `main` ブランチに向けた **Pull Request が作成（`opened`）・再オープン（`reopened`）・追加 push（`synchronize`）されたとき**に動きます（既定のイベント。PR の本文を編集しただけでは動きませんし、`main` への直接 push でも動きません）。
2. **実行されません**。`needs: lint` があるため、`lint` が成功したときだけ `test` が動きます。
3. ジョブごとに**別の新しい仮想マシン**で動くため、`lint` で取得したコードは `test` には引き継がれないからです。

</details>

### 問題 3：Secrets の扱い

デプロイ用の API キーを GitHub Actions で使いたいとき、次のうち安全な方法はどれですか？

- A：`.github/workflows/ci.yml` に `API_KEY: "abc12345"` と直書きする。
- B：リポジトリの Settings → Secrets に `DEPLOY_API_KEY` を登録し、YAML には次のように書く。

```yaml
env:
  API_KEY: ${{ secrets.DEPLOY_API_KEY }}
```

- C：`main.go` の中に定数として書き、コミットする。

<details>
<summary>答え合わせ</summary>

**B** が安全です。A や C はリポジトリの履歴に鍵が残ってしまい、漏えいの原因になります。また YAML では `env:` の次の行に半角スペースで字下げして `API_KEY:` を書きます。

</details>

### 問題 4：承認ゲートと自動化範囲の判断（第4回・第5回）

新しい個人開発アプリで、AI に機能追加の PR を作らせています。現在の状況は次のとおりです。

- 自動テストは計算ロジックの単体テストのみで、ログイン画面やデータベース更新の確認はまだ手動。
- 本番への公開はこれまで手動で行っており、切り戻し手順はまだ試していない。

この状態で「CI が通ったら自動で本番にデプロイしよう」という提案を受けたとき、今すぐ自動化してよい範囲と、人の確認を残すべき範囲を答えてください。

<details>
<summary>ヒント</summary>

「PR 上での自動チェック」「ステージング（検証環境）への反映」「本番への反映」の 3 つに分けて、失敗したときの影響と戻しやすさを比べてみてください。

</details>

<details>
<summary>答え合わせ</summary>

- **今すぐ自動化してよい範囲**：PR ごとに読み取り専用権限でフォーマット・Lint・単体テスト・ビルドを回すこと（CI）。
- **段階的に進める範囲（検証環境）**：本番から隔離された検証環境（ステージング）を用意し、切り戻し手順を確認できた段階で、`main` マージ後の検証環境への自動反映を取り入れる。
- **人の確認を残すべき範囲**：PR のマージと本番への公開。ログインや DB 更新が自動テストで守られておらず切り戻しも未検証のため、本番公開には承認ゲート（継続的デリバリー）を残し、まずは切り戻し手順の確認とテスト拡充を優先するのが安全です。

</details>

## 2. よくあるエラーと対処

| 症状 | よくある原因 | 確認すること |
|---|---|---|
| push したのに Actions タブに何も出てこない | フォルダ名や拡張子の間違い、または `on:` の対象ブランチが違う | `.github/workflows/` の下に `.yml` / `.yaml` があるか、`branches: [main]` と実際のブランチ名（`main` か `master` か）が一致しているか確認する。 |
| YAML の構文エラーで即座に失敗する | インデント（スペースの数）のずれ、またはタブ文字の混入 | YAML はタブ文字を使えません。半角スペース 2 個ずつで揃っているか確認する。 |
| 手元では通るのに GitHub Actions だけ失敗する | Go のバージョン違い、またはコミットし忘れたファイルがある | `git status` で未追跡ファイルがないか、`setup-go` の `go-version` と `go.mod` のバージョンが合っているか確認する。 |
| `gofmt` のステップだけ失敗する | エディタの保存時に整形されていないファイルがある | 手元で `gofmt -w .` を実行し、差分をコミットして push する。 |

## 3. 公式資料（さらに調べたくなったとき）

- [GitHub Actions ドキュメント（日本語）](https://docs.github.com/ja/actions) — ワークフローの構文やトリガー一覧
- [GitHub Actions でシークレットを使用する](https://docs.github.com/ja/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions) — Secrets の登録と注意点
- [デプロイに環境（Environments）を使用する](https://docs.github.com/ja/actions/managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment) — 承認ゲートの設定方法
- [Go 公式ドキュメント：go vet](https://pkg.go.dev/cmd/vet) / [go test](https://pkg.go.dev/cmd/go#hdr-Test_packages)

[目次へ戻る](README.md) · [第5回　AI 駆動開発での「全自動 CI/CD」の判断軸](lessons/05-ai-dev-cicd.md)
