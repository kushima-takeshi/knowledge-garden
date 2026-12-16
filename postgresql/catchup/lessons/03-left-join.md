# 第3回　LEFT JOIN のあと、注文がない人も1件になるのはなぜ？

**目的**　人ごとに注文件数と合計金額を出します。注文が一度もない人も一覧に残し、0件・0円と表示します。まず「結合した行」と「実際の注文」を別々に数えます。

## 1. 何と何を結ぶ？

[新しい psql](../README.md#接続と再開) で次を実行します。`customer` は1人1行、`orders` は1注文1行です。注文の `customer_id` が人の `id` を指し、`amount` はその注文の金額（円）です。

```sql
CREATE TEMP TABLE customer (id integer PRIMARY KEY, name text);
CREATE TEMP TABLE orders (id integer PRIMARY KEY, customer_id integer, amount integer NOT NULL);
INSERT INTO customer VALUES (1, '青木'), (2, '森'), (3, '林');
INSERT INTO orders VALUES (11, 1, 250), (12, 1, 150), (13, 2, 500);
```

青木さんには250円と150円の注文があります。林さんにはありません。次の結果にそれぞれ何行出るか予想します。

```sql
SELECT c.name, o.id AS order_id, o.amount
FROM customer AS c
INNER JOIN orders AS o ON o.customer_id = c.id
ORDER BY c.id, o.id;
```

`AS c` と `AS o` は表の短い名前です。`ON` が組み合わせる条件です。`INNER JOIN` は相手がいる組だけを返すので、青木さんが2行、森さんが1行、林さんが0行です。

<a id="joined"></a>

## 2. 相手がいない人を残す

`INNER` だけを `LEFT` に変えます。左側は `FROM` に書いた人の表です。

```sql
SELECT c.name, o.id AS order_id, o.amount
FROM customer AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
ORDER BY c.id, o.id;
```

| name | order_id | amount |
|---|---:|---:|
| 青木 | 11 | 250 |
| 青木 | 12 | 150 |
| 森 | 13 | 500 |
| 林 | NULL | NULL |

3行から4行に増えました。林さんの名前はありますが、右側の注文番号と金額は `NULL`（値なし）です。psql では通常、空欄に見えます。

## 3. どの列を数える？

`GROUP BY` で同じ人の行を一組にします。同姓の人も区別できるよう、番号と名前でまとめます。手順2の林さんの行を見て、次の二つの数え方で違いが出るか考えます。

```sql
SELECT c.name, COUNT(*) AS joined_rows, COUNT(o.id) AS order_count,
       SUM(o.amount) AS total
FROM customer AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
GROUP BY c.id, c.name
ORDER BY c.id;
```

| 人 | 組の行数 COUNT(*) | 注文件数 COUNT(o.id) | 合計 SUM(o.amount) |
|---|---:|---:|---:|
| 青木 | 2 | 2 | 400 |
| 森 | 1 | 1 | 500 |
| 林 | 1 | 0 | NULL |

`COUNT(*)` は林さんを残すための1行も数えます。`COUNT(o.id)` は注文番号に値のある行だけを数えます。実際の注文には必ず番号があるので、これで注文の件数が分かります。

**なぜ青木さんの合計は900円にならない？** 全注文をまとめれば900円ですが、青木さんの組に入るのは250円と150円だけです。合計する前に、どの行が同じ組になるかを確認します。

## 4. 合計の空欄を0にする

`SUM` に足せる値がないと結果は `NULL` です。`COALESCE` は左から順に引数を調べ、最初の `NULL` でない値を返します。次の二つはそれぞれいくつでしょうか。

```sql
SELECT COALESCE(400, 0), COALESCE(NULL::integer, 0);
```

左は400をそのまま返します。右は最初の値がないので次の0を返します。`::integer` は整数型であることを示します。

**試してみる**　手順3の結果を「名前、注文件数、合計金額」の3列にしてください。林さんの合計は0円です。元の注文には行を追加しません。

<details>
<summary>完成形と確認する行</summary>

```sql
SELECT c.name, COUNT(o.id) AS order_count,
       COALESCE(SUM(o.amount), 0) AS total
FROM customer AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
GROUP BY c.id, c.name
ORDER BY c.id;
```

青木さんは2件・400円、森さんは1件・500円、林さんは0件・0円です。

</details>

## 5. 応用　行を絞るか、組を絞るか

合計400円以上の人を探します。`WHERE o.amount >= 400` で注文を先に絞ると、青木さんの2行はどうなるでしょうか。次に、注文が0件の人だけを探す条件も考えてください。

<details>
<summary>ヒント　400円と比べるのはどの値？</summary>

青木さんの注文を1行ずつ見た場合と、2行を1組にして合計した場合を比べてください。組ごとの集計結果に条件を付けるときは、`GROUP BY` の後に `HAVING` を使えます。

</details>

<details>
<summary>条件を入れる場所と理由</summary>

`WHERE` では250円と150円の両方が消え、森さんしか残りません。その `WHERE` を外してから、手順4の `GROUP BY` と `ORDER BY` の間に `HAVING SUM(o.amount) >= 400` を入れると、組ごとの合計で判定でき、青木さんと森さんが残ります。

注文0件なら代わりに `HAVING COUNT(o.id) = 0` を使います。林さんだけが残ります。金額が0円以上という条件では、注文がある人も含まれます。

</details>

[第2回　更新](02-returning.md) · [第4回　制約](04-constraints.md) · [第7回　期間を指定した集計](07-month-summary.md)
