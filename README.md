# Knowledge Garden — 開発中の疑問から作る教材

[学習記録・続きから](learning-log/README.md) ・ [教材の変更履歴](HISTORY.md) ・ [学習の傾向](PROFILE.md) ・ [教材の更新手順](AGENTS.md)

開発中に同じところで迷ったら、その会話で **「これ、教材にして」** と頼む。エージェントが既存の章を探して具体例を加えるか、新しい教材を作り、きっかけと変更箇所を学習履歴に残す。

**「今日は PostgreSQL の続きをやろう」** と頼むと、[学習支援スキル](skills/study-companion/SKILL.md)が前回の続きに案内する。Markdown を開いて自分で試し、困ったらヒントを頼む。開始時の復習テストはない。

学習中に **「今日はここまで」** と伝えると、エージェントが公開用の要約と再開位置を記録する。保存したくない日は「今日は記録なしで」と伝える。会話を閉じるだけでは保存されない。

## 別のプロジェクトから使う

**[初回設定と動作確認](docs/agents.md)** ・ [教材作成スキル](skills/learning-materials/SKILL.md)

Antigravity で `agy` が使える場合は、次の1行で登録できます。

```sh
agy plugin install https://github.com/kushima-takeshi/knowledge-garden
```

新しい会話で「Knowledge Garden で、未学習の教材が1回と表示される理由を探して。変更はしないで」と試せます。アプリだけで登録する方法、Web、Codex、Claude Code、Cursor の設定は[初回設定](docs/agents.md)にあります。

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

Java と比較しながら Rails API と React の連携を学ぶ。登録リクエストの流れを追う例と、ルーティング、永続化、入力検証など7つの比較メモを収録。\n