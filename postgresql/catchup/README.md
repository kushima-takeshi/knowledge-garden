# PostgreSQL 実践入門

SQL を一か所変えると、返る行や保存される値がどう変わるかを試します。各回に必要な表とデータを載せています。別のアプリの起動や前の回のデータは不要です。

## どこから始める？

初めてなら [準備](lessons/00-setup.md) へ。すでに接続できるなら、調べたい行から始められます。チェックは取り組んだ回を示します。

- [ ] [準備　表と行](lessons/00-setup.md)　同じ番号が2回出てくるのはなぜ？
- [ ] [第1回　検索と並べ替え](lessons/01-filter-sort.md)　同じ値段の商品も順番を固定して取り出す。
- [ ] [第2回　追加・変更・削除と RETURNING](lessons/02-returning.md)　今変更した行だけを受け取る。
- [x] [第3回　結合と集計](lessons/03-left-join.md)　注文がない人の件数が1になる理由を追う。
- [x] [第4回　制約](lessons/04-constraints.md)　数量の0と未入力を別々に防ぐ。
- [x] [第5回　トランザクション](lessons/05-transactions.md)　送金をまとめて取り消し、別の接続と更新が重なる場面を試す。
- [x] [第6回　インデックス](lessons/06-indexes.md)　5行を返すために何行を調べたか、実行計画を読む。
- [x] [第7回　期間を指定した集計](lessons/07-month-summary.md)　指定月に売れなかった商品も一覧に残す。
- [ ] [応用問題・エラー対処・公式資料](review.md)　別の表で同じ考え方を試す。

## 接続と再開

Docker を使う理由や、DB のデータがどこに残るかを知りたいときは、[コンテナの仕組み](../../containers/topics/basics.md)でこの教材の設定を読み解けます。

Docker と Docker Compose を使います。PostgreSQL 16 と、SQL を入力する道具 `psql` はコンテナに入っています。リポジトリのルートから次を実行します。

```sh
cd postgresql/catchup
docker compose up -d
docker compose exec db pg_isready -U learner -d study_lab
```

`accepting connections` が出たら次を実行します。起動直後は数秒待って最後の確認を繰り返してください。

```sh
docker compose exec db psql -U learner -d study_lab
```

**各回を新しい接続で開始**し、そのページの SQL を上から同じ接続で試します。`CREATE TEMP TABLE` で作る表はその接続だけで使え、閉じると消えます。第5回の後半だけは接続を二つ使い、共有する表を最後に自分で削除します。終わったら `\q` で閉じ、ターミナルで `docker compose stop` を実行します。

以前の版で学習した場合も、同じ練習用 DB をそのまま使えます。初期化やボリュームの削除は不要です。以前の表には触れません。過去の記録と当時の SQL を照合するときは[改訂前の教材](https://github.com/kushima-takeshi/knowledge-garden/tree/bb2deeab5b14830a399a97a70ac3da6fe9eb7cd9/postgresql/catchup)を参照してください。
