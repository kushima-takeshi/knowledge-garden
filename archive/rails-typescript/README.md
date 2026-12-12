# Spring Boot の経験から Rails と TypeScript を読み直す

[教材一覧](../../README.md) ・ [技術の対応表](docs/tech-gap-matrix.md) ・ [実装時の記録](docs/spikes/01-skill-gap-crud.md) ・ [検証アプリと起動手順](https://github.com/kushima-takeshi/rails-typescript-readiness-spike/tree/34c89aed986517d97e8e75540f67490dc7aa8f6f)

Java と Spring Boot の経験を生かして Rails に慣れるための検証記録。小さなアプリで、API と画面をつなぎながら Spring Boot との違いを確かめた。

## 1件の登録を追ってみる

**タイトルを空にして送ったとき、どこで保存が止まる？** 下の順にそれぞれの処理をたどると、画面側とサーバー側の責任の境目が分かる。

1. [TypeScript の createSkillGap](https://github.com/kushima-takeshi/rails-typescript-readiness-spike/blob/34c89aed986517d97e8e75540f67490dc7aa8f6f/frontend/src/api/skillGaps.ts) が入力を `skill_gap` で包み、`POST /api/v1/skill_gaps` に送る。
2. [Rails の create](https://github.com/kushima-takeshi/rails-typescript-readiness-spike/blob/34c89aed986517d97e8e75540f67490dc7aa8f6f/backend/app/controllers/api/v1/skill_gaps_controller.rb) が受け付けるキーを絞り、`SkillGap.new` でモデルを作る。
3. [SkillGap モデル](https://github.com/kushima-takeshi/rails-typescript-readiness-spike/blob/34c89aed986517d97e8e75540f67490dc7aa8f6f/backend/app/models/skill_gap.rb) には `title` の必須チェックがある。空のタイトルが API に届くと `save` が失敗し、コントローラはエラーを返す。
4. TypeScript 側の `request` は `response.ok` を調べ、失敗時にはステータスと本文を呼び出し元に渡す。

## 知りたい違いから読む

| 疑問 | 比較メモ |
|---|---|
| リクエストはどの処理に届く？ | [ルーティングとコントローラ](docs/java-spring-comparison/01-routing-and-controllers.md) |
| データの保存は誰が担当する？ | [Active Record と JPA](docs/java-spring-comparison/02-active-record-vs-jpa.md) |
| テーブルの変更はどう管理する？ | [マイグレーション](docs/java-spring-comparison/03-migrations.md) |
| 不正な入力はどこで止める？ | [バリデーション](docs/java-spring-comparison/04-validations.md) |
| 親子関係はどう書く？ | [関連付け](docs/java-spring-comparison/05-associations.md) |
| ステータスは DB にどう保存する？ | [列挙型](docs/java-spring-comparison/06-enums-and-status.md) |
| API の結果を画面でどう受け取る？ | [TypeScript と API](docs/java-spring-comparison/07-typescript-api-client.md) |

[元の資料索引](docs/README.md)の「今後追加」などの記述は検証当時のもの。上の7本はすべて収録済み。

## 保存範囲

2026-07-13 の [34c89ae](https://github.com/kushima-takeshi/rails-typescript-readiness-spike/tree/34c89aed986517d97e8e75540f67490dc7aa8f6f/docs) にある docs 全14ファイルを保存した。文中の backend や frontend は元のアプリ内のパスを指す。実行環境とコードは当時の版にリンクし、同じアプリを二か所で保守せずに済むようにした。今後別の開発でも出てきた疑問は、この記録を参照しながら独立した教材として扱う。
