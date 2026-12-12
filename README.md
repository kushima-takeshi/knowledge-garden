# Knowledge Garden — 開発中の疑問から作る教材

[学習履歴](HISTORY.md) ・ [学習の傾向](PROFILE.md) ・ [教材の更新手順](AGENTS.md)

開発中に同じところで迷ったら、その会話で **「これ、教材にして」** と頼む。エージェントが既存の章を探して具体例を加えるか、新しい教材を作り、きっかけと変更箇所を学習履歴に残す。

## 教材一覧

### Go を基礎から復習する

[全10章の入門ガイド](go/beginner-kit/GO_BEGINNER_GUIDE.md) ・ [実行手順](go/beginner-kit/README.md) ・ [練習問題](go/beginner-kit/EXERCISES.md) ・ [解説](go/beginner-kit/ANSWERS.md)

Java を足場に、文法から学習記録 API、並行処理までを扱う。実行は `cd go/beginner-kit` の後に `go test ./...`。自分で書いた [E1〜E5 の実装](go/beginner-kit/practice/exercises.go)と[模範解答](go/beginner-kit/answers/exercises.go)を見比べられる。

- **interface を復習する**なら、第6章と [E5 の変更差分](https://github.com/kushima-takeshi/go-beginner-kit/commit/f216f73407ecaec675aac690d7c6544a47c59ccd)を一緒に読む。
- **HTTP の流れを追う**なら、第9章から [ハンドラ](go/beginner-kit/cmd/api/handlers.go)と[テスト](go/beginner-kit/cmd/api/handlers_test.go)へ進む。

### PostgreSQL で学習記録を集計する

[4教材のうち2件が消える原因を追う](postgresql/catchup/README.md) ・ [環境の準備](postgresql/catchup/lessons/00-setup.md) ・ [結合と集計](postgresql/catchup/lessons/03-left-join.md) ・ [月別集計の演習](postgresql/catchup/lessons/07-month-summary.md) ・ [復習問題](postgresql/catchup/review.md)

**今月の記録がない教材も、一覧に0分として表示するには？** 教材4件と記録5件で、日付の条件を `ON` と `WHERE` に置いたときの違いを試せる。準備は約10分、各回は約25分。Docker Compose の実行場所は `postgresql/catchup`。

## 過去の技術検証

[Spring Boot から Rails と TypeScript へ](archive/rails-typescript/README.md)

Java と比較しながら Rails API と React の連携を学ぶ。登録リクエストの流れを追う例と、ルーティング、永続化、入力検証など7つの比較メモを収録。

## 別のプロジェクトで使うには

このリポジトリを参照・更新できるエージェントの共通指示に、次の文を一度だけ登録する。リンクがコピーされない場合は、[AGENTS.md](AGENTS.md) の URL か手元のファイルの絶対パスを添える。

> 教材の作成や追記を頼まれたら、[kushima-takeshi/knowledge-garden の AGENTS.md](https://github.com/kushima-takeshi/knowledge-garden/blob/main/AGENTS.md) を読み、会話中の疑問を一般化して、教材と学習履歴をそちらに保存してください。開発中のリポジトリには教材を追加しないでください。

このリポジトリを直接開いている場合、AGENTS.md を自動で読むエージェントではそのまま依頼できる。別チャットに会話内容が引き継がれないときは「Go のスライスで append 後に元の値が変わる条件を教材にして」のように、疑問をひとこと添える。

### Codex で複数のプロジェクトから使う場合

ローカルの Codex では、共通指示の代わりに[教材作成スキル](skills/learning-materials/SKILL.md)を登録できる。macOS または Linux で、このリポジトリのルートから初回だけ実行する。既存の同名スキルは上書きしない。

```sh
mkdir -p "$HOME/.agents/skills"
target="$HOME/.agents/skills/learning-materials"
if [ ! -e "$target" ] && [ ! -L "$target" ]; then
  ln -s "$PWD/skills/learning-materials" "$target"
fi
```

教材リポジトリを移動するとリンクの更新が必要になる。別の端末やクラウド環境には設定が引き継がれない。各環境で教材の読み書きが許可されていることを確認する。
