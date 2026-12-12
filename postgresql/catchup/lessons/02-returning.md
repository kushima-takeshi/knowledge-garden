# 第2回　どの行を変えたかを受け取る

**25分**（予想 5分 → 実行 15分 → 説明 5分）  
**終了したら**: 登録・変更・削除の結果行を `RETURNING` で確認できる。更新0件がエラーではないと言える。  
**前提**: [開始時のデータ](00-setup.md#start-data)。この回の最後は `ROLLBACK` するので、手順どおりなら件数は変わりません。

API で教材を登録した直後、データベースが採番した ID を返したいとします。PostgreSQL の `RETURNING` を付けると、その文から値を取得できます。

## 見る

次を**1文ずつ**実行します。貼る前に、挿入直後の `level`、更新後の `level`、削除時に返る列を書いてください。

```sql
BEGIN;
```

```sql
INSERT INTO resource (title)
VALUES ('索引の練習')
RETURNING id, title, level;
```

```sql
UPDATE resource
SET level = 2
WHERE title = '索引の練習'
RETURNING id, level;
```

```sql
DELETE FROM resource
WHERE title = '索引の練習'
RETURNING id, title;
```

```sql
ROLLBACK;
```

`title` には一意制約があるので、この条件に一致するのは最大1行です。更新APIでは、パスで受け取った ID を条件にするのが一般的です。`UPDATE` と `DELETE` は、`WHERE` を省くと全行が対象になります。

<details>
<summary>答え合わせ（予想を書いてから開く）</summary>

挿入時の `level` は既定値の 1、更新後は 2 です。削除時も、消した行の ID と title が返ります。

`ROLLBACK` すると、この接続から見た挿入は残っていません。採番に使うシーケンスはロールバックしても巻き戻らないので、次に挿入する ID は飛びます。ID の連続性はテスト条件に含めません。

</details>

## 手を動かす

存在しない ID を更新すると、エラーになるでしょうか。次を実行する前に、エラーになるか、件数はいくつかを書いてください。

```sql
UPDATE resource SET level = 2 WHERE id = -1 RETURNING id;
```

<details>
<summary>答え合わせ（予想を書いてから開く）</summary>

返る行は0件で、psql には `UPDATE 0` と表示されます。エラーにはなりません。更新APIで「対象がなければ 404」という仕様なら、アプリケーション側で更新件数や返却行の有無を判定します。

</details>

## 持ち帰る

本を閉じて、次を言う。

> `RETURNING` で、その文が変更した行を受け取れる。一致する行がなくても `UPDATE` は成功し、件数は 0 になる。シーケンスはロールバックしても戻らない。

[第1回　検索](01-filter-sort.md) · [第3回　結合と集計](03-left-join.md)
