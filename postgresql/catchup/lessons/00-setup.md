# 準備　小さな学習記録DBを作る

**10分**  
**終了したら**: `study_lab` に `learner` で接続でき、教材4件・記録5件だと確認できる。  
**次**: [第1回　検索](01-filter-sort.md)

Docker と Docker Compose を使います。接続にはコンテナ内の `psql` を使います。すでに PostgreSQL がある場合は、空の練習用データベースを自分で作り、[sql/init.sql](../sql/init.sql) だけ実行しても構いません。

## 1. 起動して接続する

リポジトリのルートから `cd postgresql/catchup` で移動します。このフォルダには [compose.yaml](../compose.yaml) があります。データベースのファイルは専用ボリュームに保存されます。そのフォルダで次を実行します。2行目で `accepting connections` と出たら3行目へ進みます。起動直後で応答がなければ、数秒後に2行目を再実行します。

```sh
docker compose up -d
docker compose exec db pg_isready -U learner -d study_lab
docker compose exec db psql -U learner -d study_lab
```

`study_lab=#` が表示されたら接続完了です。ここからの SQL は、この画面に貼り付けます。

```sql
SELECT current_database(), current_user;
```

教材の設定なら `study_lab | learner` になります。

SQL は末尾の `;` で実行します。psql の操作は `\` で始まり、行末の Enter で実行します。表の一覧は `\dt`、表定義は `\d resource`、終了は `\q` です。プロンプトが `study_lab-#` になったら、SQL の続きを待っています。取り消すには Ctrl+C を押します。

## 2. 表の役割を読む

「SQL基礎を月曜日に25分、火曜日に15分読んだ」とき、教材は1件、学習記録は2件です。`resource` は**1教材につき1行**、`study_session` は**1回の学習につき1行**です。`study_session.resource_id` が、どの教材を読んだかを示します。

定義と初期データは [sql/init.sql](../sql/init.sql) にあります。実行する前にファイルを開き、主キー、`REFERENCES`、`CHECK` がどの列にあるかを見てください。第4回で、この定義を制約の側から読み直します。

## 3. 開始状態を入れる

> **練習用 DB 専用**　この操作で `study_session` と `resource` を作り直します。手元の別のデータベースには実行しないでください。

psql を `\q` で抜け、`postgresql/catchup` で次を実行します。標準入力を渡すため `-T` を付けます。

```sh
docker compose exec -T db psql -U learner -d study_lab -v ON_ERROR_STOP=1 -f - < sql/init.sql
```

もう一度 psql に入り、件数を確認しても同じ結果です。

```sql
SELECT (SELECT COUNT(*) FROM resource) AS resources,
       (SELECT COUNT(*) FROM study_session) AS sessions;
```

**開始時は教材4件、記録5件です。** このスクリプトは表を作り直すので、データがずれたときも同じコマンドで開始状態に戻せます。

<a id="start-data"></a>

## 開始時のデータ

挿入順に ID が 1 から付きます。この後の回は、この対応を前提にしています。

| id | 教材 | level | 学習記録 |
|---:|---|---:|---|
| 1 | SQL基礎 | 2 | 2026-04-01 に 25分、2026-04-02 に 15分 |
| 2 | Java設計 | 3 | 2026-04-02 に 40分、2026-05-01 に 10分 |
| 3 | Docker入門 | 1 | なし |
| 4 | DB設計 | 2 | 2026-03-31 に 30分だけ |

Docker入門は記録が一度もありません。DB設計の記録は3月だけです。この違いを、第3回と仕上げで使います。

## 次回以降

同じフォルダで、起動と接続の手順を繰り返します。学習を終えるときは `\q` のあと、ターミナルで `docker compose stop` と入力します。表とデータは次回も残ります。ボリュームまで消す操作は、開始状態に戻す目的では不要です。戻すときは `sql/init.sql` を再実行します。

[第1回　検索](01-filter-sort.md)へ進みます。
