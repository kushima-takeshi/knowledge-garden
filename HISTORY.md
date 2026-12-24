# 教材の変更履歴

どんな疑問やつまずきから、どの教材を作ったり直したりしたかを、新しい順に記録します。

各回の試行と再開位置は[学習記録](learning-log/README.md)に残します。採点や通知など、リポジトリの運用に関する変更は PR と Git の履歴で確認できます。

[教材一覧](README.md) ・ [共通の指導方針](PROFILE.md)

| 日付 | 種別 | きっかけ・疑問 | 教材と変更内容 |
|---|---|---|---|
| 2026-12-24 | 作成 | ログ処理のレビューで、シングルトンが変更可能な状態を持つと何が起きるかを理解したかった。 | [シングルトンとログの実験](java/singleton-logging/README.md)に、ID の混入を再現する Java の例、`final` の読み方、ログの形式を保つ修正課題を追加。 |
| 2026-12-22 | 作成 | PostgreSQL に Docker を選ぶ理由と、AI の作業ごとにコンテナを分ける意味を知りたかった。 | [コンテナの仕組み](containers/topics/basics.md)に、仮想マシンとの違いと、二つのコンテナでファイルの残り方を比べる実験を追加。 |
| 2026-12-17 | 作成 | AI 駆動開発で CI/CD による全自動化の提案を受けるが、CI/CD や Lint・GitHub Actions の仕組みが分からず判断できなかった。 | [CI/CD 実践入門](cicd/basics/README.md)を新規作成。手元での Go チェックから GitHub Actions、CD の安全設計、AI 駆動開発での判断軸までを収録。 |
| 2026-12-13 | 改善 | 読み返すたびに開発中のアプリの仕様を思い出す必要があった。 | [PostgreSQL 実践入門](postgresql/catchup/README.md)を各回の例とデータで完結する構成に変更。 |
| 2026-12-12 | 改善 | SQL の手順が短くまとまり、各操作の目的と結果の読み方が分かりにくかった。 | [PostgreSQL 入門](postgresql/catchup/README.md)を画面の課題から始める構成に変更。[結合の途中結果](postgresql/catchup/lessons/03-left-join.md)、[月別集計で行が消える例](postgresql/catchup/lessons/07-month-summary.md)、[別条件の演習](postgresql/catchup/review.md)を追加。 |
| 2026-12-12 | 取込 | 開発に必要な PostgreSQL の基礎を、記録のない教材も含める集計で練習したかった。 | [PostgreSQL 実践入門](postgresql/catchup/README.md)の各回、演習用 DB、[復習問題](postgresql/catchup/review.md)を収録。元の練習環境とボリュームを分けた。 |
| 2026-12-12 | 取込 | Spring Boot から Rails に移るとき、入力検証やデータ保存をどこに書くのか確かめたかった。 | [比較メモと検証記録](archive/rails-typescript/README.md)を保存。登録処理を読み直す案内を添え、[当時のアプリ](https://github.com/kushima-takeshi/rails-typescript-readiness-spike/tree/34c89aed986517d97e8e75540f67490dc7aa8f6f)にリンクした。 |
| 2026-12-12 | 取込 | 現在の開発で Go を使うため、基礎理解を補いたかった。 | [入門ガイドと演習](go/beginner-kit/README.md)を[元の版](https://github.com/kushima-takeshi/go-beginner-kit/tree/f216f73407ecaec675aac690d7c6544a47c59ccd)から取り込み、4件の変更を順番に再現した。 |
