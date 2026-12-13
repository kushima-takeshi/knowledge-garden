# 準備　表の1行は何を表す？

一人が本を2冊借りました。人の表に1行、貸出の表に2行あります。同じ番号が繰り返される列を見つけ、**人を数えることと貸出を数えること**を区別します。

## 1. PostgreSQL に接続する

[起動と接続のコマンド](../README.md#接続と再開)をターミナルで実行します。`study_lab=#` と表示されたら SQL を入力する道具 `psql` が起動しています。練習用 DB にいることを確認します。

```sql
SELECT current_database(), current_user;
```

`study_lab | learner` なら準備完了です。SQL は末尾の `;` で実行します。`study_lab-#` は入力の続き待ちです。入力を取り消すには Ctrl+C を押します。

## 2. 小さな表を作る

`CREATE TEMP TABLE` は今の接続だけで使える一時テーブルを作ります。括弧の中は列名と型です。`integer` は整数、`text` は文字列です。`INSERT INTO` で行を入れます。

<a id="start-data"></a>

```sql
CREATE TEMP TABLE reader (id integer PRIMARY KEY, name text);
CREATE TEMP TABLE loan (id integer PRIMARY KEY, reader_id integer, book text);
INSERT INTO reader VALUES (1, '青木');
INSERT INTO loan VALUES (10, 1, '図鑑'), (11, 1, '詩集');
```

`PRIMARY KEY` は表の中で1行を特定する目印です。貸出番号は10と11で異なります。同じ人が借りたので `reader_id` は両方とも1です。

## 3. 二つの番号を読み分ける

`SELECT` で表示する列を選び、`FROM` で表を指定し、`WHERE` で条件に合う行だけを残します。

```sql
SELECT id, name FROM reader WHERE id = 1;
SELECT id, reader_id, book FROM loan WHERE reader_id = 1 ORDER BY id;
```

一つ目は `1 | 青木` の1行。二つ目は貸出番号順に次の2行です。

| id（貸出番号） | reader_id（人の番号） | book |
|---:|---:|---|
| 10 | 1 | 図鑑 |
| 11 | 1 | 詩集 |

**試してみる**　二つ目の条件だけを `WHERE id = 1` に変えると何行でしょうか。実行前に、どの列を調べるか指で追ってください。

<details>
<summary>答えと理由</summary>

0行です。貸出番号1は存在しません。人の番号1を探すには `reader_id` を使います。別の表にも `id` が出てきたら、その表の1行が何を表すかを先に確かめます。

</details>

<a id="reset"></a>

## 4. 終了とやり直し

psql で `\d loan` を実行すると列の定義、`\dt` で見える表の一覧を確認できます。これらは Enter だけで実行します。`\q` で接続を閉じると一時テーブルは消えます。やり直すには再接続し、その回の表を作るところから始めます。

接続とこの例だけを一括で確認したい場合は、ターミナルの `postgresql/catchup` で次を実行できます。[確認用 SQL](../sql/init.sql) は終了とともに表を破棄します。ほかの回の準備には不要です。

```sh
docker compose exec -T db psql -U learner -d study_lab -v ON_ERROR_STOP=1 -f - < sql/init.sql
```

[目次](../README.md) · [第1回　検索](01-filter-sort.md)
