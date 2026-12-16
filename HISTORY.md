# 教材の変更履歴

各回の試行と再開位置は[学習記録](learning-log/README.md)に残します。

[教材一覧](README.md) ・ [共通の指導方針](PROFILE.md)

新しい記録が上。疑問とそれを受けて変えた箇所を一緒に残す。変更前の説明や差分は Git の履歴から読める。

| 日付 | 種別 | きっかけ・疑問 | 教材と変更内容 |
|---|---|---|---|
| 2026-12-16 | 改善 | 完了通知から採点するとき、どこまでを Python に任せるとよいか。 | [採点手順](.github/review/README.md)を整理し、通知の照合、重複確認、集計を一つのコマンドで行えるようにした。 |
| 2026-12-16 | 改善 | 定期監視をやめて、検証が終わった教材だけを採点したい。 | [完了コメントの通知と確認手順](.github/review/README.md)を追加。 |
| 2026-12-15 | 改善 | 教材の実行手順まで検証し、追加の API 利用を避けながら採点と結果の投稿まで自動化したい。 | [PR の動作検証と採点手順](.github/review/README.md)を追加。 |
| 2026-12-14 | 改善 | 作成者が変わっても学習範囲や説明の深さをそろえ、教材の品質と本人への適合性を別々に確かめたい。 | [作成基準](docs/material-guidelines.md)と[レビュー基準](docs/material-review.md)を追加。 |
| 2026-12-13 | 改善 | 読み返すたびに開発中のアプリの仕様を思い出す必要があった。 | [PostgreSQL 実践入門](postgresql/catchup/README.md)を各回の例とデータで完結する構成に変更。[課題の追加手順](AGENTS.md)にも前提の書き方を明記。 |
| 2026-12-12 | 学習支援 | 各回の結果が共通の方針にも重複していた。 | [共通の方針](PROFILE.md)、教材別のメモ、[各回の記録](learning-log/README.md)の使い分けを[更新手順](AGENTS.md#学習情報の扱い)に追加。 |
| 2026-12-12 | 改善 | 表紙からは、各教材を何のために用意したのか分かりにくかった。 | [教材一覧](README.md)に学習のきっかけと目標を記載し、[更新手順](AGENTS.md)に今後の掲載ルールを追加。 |
| 2026-12-12 | 学習支援 | 同じ教材の続きから、自分で試しながら学習したい。 | [学習支援スキル](skills/study-companion/SKILL.md)と[第3回の学習記録](learning-log/2026/2026-12-12-postgresql-03.md)を追加。第3回の進捗を更新。 |
| 2026-12-12 | 改善 | SQL の手順が短くまとまり、各操作の目的と結果の読み方が分かりにくかった。 | [PostgreSQL 入門](postgresql/catchup/README.md)を画面の課題から始める構成に変更。[結合の途中結果](postgresql/catchup/lessons/03-left-join.md)、[月別集計で行が消える例](postgresql/catchup/lessons/07-month-summary.md)、[別条件の演習](postgresql/catchup/review.md)を追加。 |
| 2026-12-12 | 取込 | 開発に必要な PostgreSQL の基礎を、記録のない教材も含める集計で練習したかった。 | [PostgreSQL 実践入門](postgresql/catchup/README.md)の各回、演習用 DB、[復習問題](postgresql/catchup/review.md)を収録。元の練習環境とボリュームを分けた。 |
| 2026-12-12 | 取込 | Spring Boot から Rails に移るとき、入力検証やデータ保存をどこに書くのか確かめたかった。 | [比較メモと検証記録](archive/rails-typescript/README.md)を保存。登録処理を読み直す案内を添え、[当時のアプリ](https://github.com/kushima-takeshi/rails-typescript-readiness-spike/tree/34c89aed986517d97e8e75540f67490dc7aa8f6f)にリンクした。 |
| 2026-12-12 | 取込 | 現在の開発で Go を使うため、基礎理解を補いたかった。 | [入門ガイドと演習](go/beginner-kit/README.md)を[元の版](https://github.com/kushima-takeshi/go-beginner-kit/tree/f216f73407ecaec675aac690d7c6544a47c59ccd)から取り込み、4件の変更を順番に再現した。 |
