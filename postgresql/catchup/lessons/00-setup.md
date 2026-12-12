# 準備　小さな学習記録DBを作る

**約10分。** 「SQL基礎」を昨日と今日の2回読んだとします。アプリには、教材名を1件だけ表示しながら、それぞれの日付と時間を残したい。そこで教材と学習記録を別々の表に保存します。今日はこの2つの表を用意し、ひとつの教材に記録がどう結び付くかを確かめます。

| どこで操作する？ | 何をする？ |
|---|---|
| ターミナル | `docker compose` で DB を起動し、接続する |
| `study_lab=#` と出た画面（psql） | SQL を送って、DB が返した行を読む。`\q` でターミナルに戻る |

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

表は行と列でできています。1行は1件のデータ、列はタイトルや日付といった項目です。`resource` は**1教材につき1行**、`study_session` は**1回の学習につき1行**です。`study_session.resource_id` が、どの教材を読んだかを示します。

定義と初期データは [sql/init.sql](../sql/init.sql) にあります。今は `CREATE TABLE` が表を作り、`INSERT INTO` が行を入れる、という読み方で十分です。入力値を制限するルールは第4回で扱います。

<a id="reset"></a>

## 3. 開始状態を入れる

> **練習用 DB 専用**　この操作で `study_session` と `resource` を作り直します。手元の別のデータベースには実行しないでください。

psql を `\q` で抜け、`postgresql/catchup` で次を実行します。標準入力を渡すため `-T` を付けます。

```sh
docker compose exec -T db psql -U learner -d study_lab -v ON_ERROR_STOP=1 -f - < sql/init.sql
```

最後に `4 | 5` と表示されます。もう一度、ターミナルで次を実行して psql に入ります。

```sh
docker compose exec db psql -U learner -d study_lab
```

まず2つの表の件数を確認します。`COUNT(*)` は行の数を数えます。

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

## 4. 「SQL基礎」の2回分を探す

次の2文を順に実行してください。`SELECT` の後ろは表示したい列、`FROM` の後ろは表の名前です。`WHERE` で条件に合う行に絞ります。

```sql
SELECT id, title FROM resource WHERE id = 1;
SELECT id, resource_id, studied_on, minutes
FROM study_session WHERE resource_id = 1 ORDER BY id;
```

最初の結果は `1 | SQL基礎` の1行です。次の結果で、同じ数字が2回出てくる列を探してください。

| id（記録の番号） | resource_id（教材の番号） | studied_on | minutes |
|---:|---:|---|---:|
| 1 | 1 | 2026-04-01 | 25 |
| 2 | 1 | 2026-04-02 | 15 |

2行目は「記録2番、教材1番」です。ここで `id = 1` と書くと、記録1番しか取り出せません。第3回では、この教材番号を頼りに2つの表をつなぎます。

**確認問題**　今度は「Docker入門」を探します。両方の条件の `1` を `3` に変えると、それぞれ何行でしょうか。

<details>
<summary>結果と理由</summary>

教材は1行、記録は0行です。教材を登録しただけでは学習記録は作られません。記録の表だけで一覧を作ると、Docker入門が抜ける理由がここにあります。

</details>

## 次回以降

同じフォルダで、起動と接続の手順を繰り返します。学習を終えるときは `\q` のあと、ターミナルで `docker compose stop` と入力します。表とデータは次回も残ります。ボリュームまで消す操作は、開始状態に戻す目的では不要です。戻すときは `sql/init.sql` を再実行します。

[第1回　検索](01-filter-sort.md)へ進みます。
