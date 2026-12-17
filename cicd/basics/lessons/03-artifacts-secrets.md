# 第3回　ビルド成果物と秘密情報の扱い

**疑問**　CI でビルドした実行ファイルは実行が終わるとどうなるのか？ また、デプロイや外部 API に必要なパスワードや鍵は、コードに書かずにどうやって渡すのか？

**短い答え**　ジョブが終わると仮想マシンは消えるため、残したいファイルは **Artifact（成果物）** として保存して次のジョブへ渡します。パスワードや API キーはリポジトリに書かず、GitHub の **Secrets** に登録して実行時だけ環境変数として読み込ませます。

**目的**　ジョブ間でファイルを受け渡す仕組み（`needs` と Artifact）と、Secrets を安全に扱う仕組みを、練習用リポジトリのワークフローで確かめます。

## 1. ジョブを分けるとファイルは消える

GitHub Actions では、1 つの `job` が終わるたびにその仮想マシンは破棄されます。そのため、`build` ジョブで作った実行ファイルを別の `deploy` ジョブで使いたい場合、そのままではファイルが見つかりません。

そこで次の 2 つを組み合わせます。

1. **`needs:`**：「前のジョブが成功したら次を動かす」という順番の指定。
2. **Artifact（成果物）**：`actions/upload-artifact` で一時保存し、次のジョブで `actions/download-artifact` で取り出す。

```text
[check ジョブ] ──(成功したら)──▶ [build ジョブ] ──(Artifact保存)──▶ [package確認ジョブ]
  テスト・Lint                    go build で app 作成               Artifactを取り出して実行
```

## 2. 成果物を受け渡すワークフローを試す

第2回で作った練習用リポジトリの `.github/workflows/ci.yml` に、ビルドして成果物を渡し、次のジョブで実行する例を追加してみます（既存の `check` ジョブの下に `build` と `verify-artifact` を足す形です）。

```yaml
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with:
          go-version: '1.22'
      - run: go vet ./...
      - run: go test -v ./...

  build:
    # check が成功したときだけ動く
    needs: check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with:
          go-version: '1.22'
      - name: 実行ファイルを作る
        run: go build -o app .
      - name: 成果物として保存する
        uses: actions/upload-artifact@v4
        with:
          name: price-app
          path: app

  verify-artifact:
    # build が成功したときだけ動く
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: 成果物を取り出す
        uses: actions/download-artifact@v4
        with:
          name: price-app
      - name: 実行権限を付けて動かす
        run: |
          chmod +x app
          ./app
```

push して Actions タブを見ると、3 つのジョブが左から右へ順番につながって表示されます。
`verify-artifact` のログに `税込価格: 1100円` と出て、画面下部の **Artifacts** 欄に `price-app` が表示されていれば成功です。

## 3. 秘密情報（Secrets）をコードに書かない理由

本番サーバーへのログイン鍵や API キーを `.github/workflows/ci.yml` に直接書いてしまうと、リポジトリを読める全員（公開リポジトリなら世界中の誰でも）に見られてしまいます。

そこで GitHub には **Secrets** という金庫のような仕組みがあります。

1. リポジトリ画面の **Settings → Secrets and variables → Actions** を開く。
2. **New repository secret** から名前（例：`DEMO_API_TOKEN`）と値（例：`dummy-secret-12345`）を登録する。
3. ワークフローでは `${{ secrets.DEMO_API_TOKEN }}` として環境変数に渡す。

```yaml
      - name: Secret の受け渡しを確認する
        env:
          MY_TOKEN: ${{ secrets.DEMO_API_TOKEN }}
        run: |
          echo "受け取った値: $MY_TOKEN"
```

### 予想してみてください

上のステップを実行したとき、Actions のログ画面には `受け取った値: dummy-secret-12345` とそのまま表示されるでしょうか？

<details>
<summary>答え合わせ</summary>

いいえ、`受け取った値: ***` のように **自動でマスク（伏せ字）** されます。GitHub Actions は Secrets に登録された値がログにそのまま漏れないよう保護してくれます。
ただし、文字列を加工（例：Base64 変換など）して出力するとマスクをすり抜けることがあるため、そもそも秘密情報を `echo` しないのが基本ルールです。

</details>

## 4. 試してみる

1. 上の `build` ジョブの `needs: check` を消したら、`check` と `build` はどんな順番で動くでしょうか？ また、`check` が失敗したとき `build` はどうなるでしょうか？
2. 練習用リポジトリに `DEMO_API_TOKEN` という仮の Secret を登録して、ログが `***` になることを実際に確かめてみてください（確認後は不要なら Secret を削除して構いません）。

<details>
<summary>答え合わせ</summary>

1. `needs: check` を消すと、`check` と `build` は**同時に（並列で）**動き出します。そのため、`check`（テスト）が失敗しても `build` がそのまま走って実行ファイルを作ってしまいます。テストが通ったものだけビルド・デプロイしたい場合は、必ず `needs:` でつなぎます。
2. ログ画面に `***` と出れば、Secrets の読み込みとマスク機能が正常に動いています。

</details>

[第2回　手元のチェックを GitHub Actions に任せる](02-github-actions-ci.md) · [第4回　CD の仕組みと安全な公開](04-cd-and-safety.md)
