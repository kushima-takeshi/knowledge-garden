# 第2回　RETURNING で今変えた行を受け取る

**目的**　名前だけ指定して行を追加し、DB が付けた番号を受け取ります。登録後に最大の番号を探す方法では、別の人が追加した行を拾う可能性があります。`RETURNING` はその文が処理した行の値を返します。

## 1. 自動で決まる列を用意する

[新しい psql](../README.md#接続と再開) で実行します。1行が1件のメモです。`IDENTITY` が番号を生成し、`DEFAULT false` が未完了を表します。ここでは見出しを一意にします。

```sql
CREATE TEMP TABLE memo (
  id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  title text NOT NULL UNIQUE,
  done boolean NOT NULL DEFAULT false
);
```

## 2. 入力しなかった列を見る

`BEGIN` からの変更は最後に取り消します。途中で失敗したら `ROLLBACK;` を実行してこの節から再開してください。

```sql
BEGIN;
INSERT INTO memo (title) VALUES ('買い物')
RETURNING id, title, done;
```

初回は `1 | 買い物 | f` です。`f` は偽を表します。番号を控えます。

## 3. 同じ番号のまま変更する

`UPDATE` で表、`SET` で新しい値、`WHERE` で対象を指定します。`UPDATE` も `DELETE` も条件を省くと全行に作用します。対象が不安なら同じ条件の `SELECT` で行を確認してから進みます。

```sql
UPDATE memo SET done = true WHERE title = '買い物'
RETURNING id, done;
```

同じ番号と `t`（真）が返ります。`UPDATE 1` の1は処理した行数です。

## 4. 削除した内容を確認する

```sql
DELETE FROM memo WHERE title = '買い物'
RETURNING id, title;
SELECT COUNT(*) FROM memo;
ROLLBACK;
```

`DELETE` は消す直前の番号と見出しを返します。その後の行数は0です。取り消すと登録前の空の表に戻ります。番号を払い出す仕組み（シーケンス）は巻き戻らないため、手順2を繰り返すと番号が進みます。

## 5. 条件に一致しないとどうなる？

`id = -1` の行はありません。エラーになるか、何行返るかを予想してから実行します。

```sql
UPDATE memo SET done = true WHERE id = -1 RETURNING id;
```

<details>
<summary>結果と理由</summary>

返る行は0件、表示は `UPDATE 0` です。SQL は正常終了します。必ず1件変更する必要があれば、返った行数を確かめてから次に進みます。`RETURNING` で値を受け取っても、トランザクションが確定したとは限りません。

</details>

[第1回　検索](01-filter-sort.md) · [第3回　結合と集計](03-left-join.md)
