# 第2回　手元のチェックを GitHub Actions に任せる

**疑問**　GitHub Actions の YAML ファイルは何を書いているのか？ どうすれば push したときに自動でチェックが走るのか？

**短い答え**　`.github/workflows/` フォルダに YAML ファイルを 1 つ置くだけです。中身は **「いつ動かすか（`on`）」「どんな環境で（`runs-on`）」「何のコマンドを順に打つか（`steps`）」** の 3 つでできています。

**目的**　練習用の GitHub リポジトリを作り、第1回で手元実行したコマンドを GitHub Actions で自動実行します。わざとテストを落として、GitHub 上でチェックが赤く止まる様子まで確かめます。

## 1. 練習用リポジトリを用意する

教材リポジトリ本体にテスト失敗のコミットを混ぜないよう、別の小さなリポジトリで試します。

1. GitHub で新しいリポジトリを 1 つ作ります（例：`cicd-practice`、公開・非公開どちらでも構いません。非公開でも無料枠で GitHub Actions が動きます）。
2. 手元の作業フォルダ（例：`~/work/cicd-practice`）にクローンし、この教材の `cicd/basics/sample/` にある 4 ファイル（`go.mod`, `main.go`, `price.go`, `price_test.go`）をコピーします。

```sh
# コピー先の例（パスは自分の環境に合わせて読み替えてください）
ls
# go.mod  main.go  price.go  price_test.go があれば OK
```

## 2. ワークフローファイルを 1 つ作る

GitHub Actions は、リポジトリ内の **`.github/workflows/`** にある `.yml`（または `.yaml`）ファイルを自動で読み込みます。

練習用リポジトリに `.github/workflows/ci.yml` を作成します。まずは「テストを実行する」の `run:` だけ穴埋めにしてあります。第1回で打ったテストコマンドを思い出しながら `<テストコマンドを書く>` の部分を埋めてみてください（迷ったら下の完成例を開いて確認できます）。

```yaml
name: Go CI

# ① いつ動かすか（main ブランチへの push と Pull Request のとき）
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

# ② 何の作業（ジョブ）を動かすか
jobs:
  check:
    # どの OS の仮想マシンで動かすか
    runs-on: ubuntu-latest

    # ③ 順番に実行する手順（ステップ）
    steps:
      # リポジトリのコードを取り出す（既製の部品「Action」を使う）
      - name: コードを取得する
        uses: actions/checkout@v4

      # 仮想マシンに Go を入れる
      - name: Go を準備する
        uses: actions/setup-go@v5
        with:
          go-version: '1.22'

      # ここからは第1回で手元実行したコマンドを並べる
      - name: フォーマットを確認する
        run: |
          unformatted=$(gofmt -l .)
          if [ -n "$unformatted" ]; then
            echo "未整形のファイルがあります: $unformatted"
            exit 1
          fi

      - name: Lint（go vet）を実行する
        run: go vet ./...

      - name: テストを実行する
        run: <テストコマンドを書く>

      - name: ビルドを確認する
        run: go build ./...
```

<details>
<summary>完成例（テストの run 行を確認する）</summary>

```yaml
      - name: テストを実行する
        run: go test -v ./...
```

</details>

### 読み方のポイント（4つだけ）

- **`uses:`** は「誰かが作ってくれた便利な部品（Action）」を呼び出します。コード取得（`actions/checkout`）や Go のインストール（`actions/setup-go`）を自分で書く手間を省けます。
- **`run:`** は「ターミナルにそのまま打つコマンド」です。第1回で手元で打ったコマンドとほぼ同じですが、ビルドだけは第1回の `go build -o app .`（実行ファイル名 `app` を指定）と違い、ここでは `go build ./...` として「全パッケージがエラーなくビルドできるか」だけを確かめています。
- **整形確認の `if [ -n "$unformatted" ]` と `exit 1`**：第1回で確認したとおり `gofmt -l .` は未整形ファイルがあっても終了コード `0` を返します。そこで `-n`（文字列が空でないか）で出力の有無を調べ、出力があった場合だけ `exit 1` で終了コードを失敗に変えています。
- ステップは上から順に実行され、**途中の 1 つが終了コード 0 以外（失敗）を返した時点で残りは止まり、全体が失敗（赤い ×）になります**。

## 3. push して緑のチェックを確認する

練習用リポジトリで現在のブランチ名を確認し、`main` でなければ名前を合わせてからコミットして push します。

```sh
git branch --show-current
# main 以外（または空のリポジトリで未表示）なら次で main に揃える
git branch -M main

git add .
git commit -m "Add sample Go code and CI workflow"
git push -u origin main
```

GitHub のブラウザ画面で練習用リポジトリを開き、上部の **「Actions」タブ** をクリックします。

- `Go CI` というワークフローが動き出し、数十秒ほどで **緑色のチェックマーク** が付きます。
- 実行結果をクリック → `check` をクリックすると、各ステップのログ（`go test -v ./...` の `PASS` など）がすべて読めます。

## 4. わざと壊して「防波堤」の動きを見る

練習用リポジトリで新しいブランチを切り、`price.go` の `+` を `-` に壊して push し、Pull Request（PR）を作ってみます。

```sh
git checkout -b test-broken-calc
# price.go の + を - に書き換えて保存する
git add price.go
git commit -m "Break tax calculation intentionally"
git push -u origin test-broken-calc
```

GitHub 上で、**`base: main` ← `compare: test-broken-calc`** の向きで PR を作成すると（`on: pull_request: branches: [main]` の条件に合致し）、PR 画面の下部に `Go CI / check` の実行状況が出ます。少し待つと **赤い ×（失敗）** になります。

「Details」を開くと、どのステップで止まったか（`テストを実行する`）と、失敗した理由（`900; want 1100`）が表示されます。その下の `ビルドを確認する` が実行されずにスキップされていることも確かめてください。

## 5. 試してみる

1. 先ほどの PR のブランチ（`test-broken-calc`）で `price.go` を `+` に直してもう一度 commit & push してください。PR 画面の赤い × がどう変わるか確認します。
2. もし `ci.yml` の `on:` から `pull_request:` を消して `push:` だけにしたら、PR を作ったときに何が起きるでしょうか？ 予想してから答え合わせを見てください。

<details>
<summary>ヒント</summary>

`push:` の下に書いてある `branches: [main]` に注目してください。作業ブランチ `test-broken-calc` に push したとき、`main` ブランチは更新されているでしょうか？

</details>

<details>
<summary>答え合わせ</summary>

1. 修正コミットを push すると、同じ PR に対して GitHub Actions が自動で再実行され、赤い × が緑のチェックマークに変わります。PR をマージする前に「直ったこと」を機械的に確認できます。
2. `pull_request:` を消して `push: branches: [main]` だけにすると、`test-broken-calc` のような作業ブランチに push しても PR を作っても CI が動きません。`main` にマージされた**後**に初めて失敗に気づくことになり、手遅れになりやすくなります。そのため「`main` 向けの PR で必ず CI を回す」のが基本です。

</details>

[第1回　手元で自動チェックの中身を動かす](01-local-checks.md) · [第3回　ビルド成果物と秘密情報の扱い](03-artifacts-secrets.md)
