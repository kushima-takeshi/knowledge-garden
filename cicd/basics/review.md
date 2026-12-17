# 確認問題・エラー対処・公式資料

このページでは、第1回〜第5回の内容を別のケースで確かめます。各問題はこのページだけで解けます。

## 1. 確認問題

### 問題 1：Lint とテストの役割分担

Go のプログラムで、次の 2 つのミスはそれぞれ `go vet`（Lint）と `go test`（テスト）のどちらで見つかりますか？

- A：`fmt.Printf("合計: %d円", "1000")` のように、数値用の `%d` に文字列を渡してしまった。
- B：割引計算で「10%引き」にするつもりが、`price - price * 20 / 100` と書いて「20%引き」になってしまった。

<details>
<summary>答え合わせ</summary>

- **A は `go vet`（Lint）**で見つかります。書式指定と型の食い違いは、実行しなくてもコードを読めば機械的に検出できるためです。
- **B は `go test`（テスト）**で見つかります。コードの書き方自体は文法も型も正しいため Lint は通り抜けますが、期待する計算結果と比べるテストで気づけます。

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
<summary>答え合わせ</summary>

1. `main` ブランチに向けた **Pull Request が作成・更新されたとき**に動きます（`main` への直接 push では動きません）。
2. **実行されません**。`needs: lint` があるため、`lint` が成功したときだけ `test` が動きます。
3. ジョブごとに**別の新しい仮想マシン**で動くため、`lint` で取得したコードは `test` には引き継がれないからです。

</details>

### 問題 3：Secrets の扱い

デプロイ用の API キーを GitHub Actions で使いたいとき、次のうち安全な方法はどれですか？

- A：`.github/workflows/ci.yml` に `API_KEY: "abc12345"` と書く。
- B：リポジトリの Settings → Secrets に `DEPLOY_API_KEY` を登録し、YAML には `env: API_KEY: ${{ secrets.DEPLOY_API_KEY }}` と書く。
- C：`main.go` の中に定数として書き、コミットする。

<details>
<summary>答え合わせ</summary>

**B** が安全です。A や C はリポジトリの履歴に鍵が残ってしまい、漏えいの原因になります。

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
