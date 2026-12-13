# 第1回　WHERE・ORDER BY・LIMIT で結果を切り分ける

**目的**　200円以上の商品を高い順に2件ずつ表示します。同じ価格なら番号の小さい順です。2ページに分けても商品が重複しないよう、並び順を決めます。

## 1. どの行が候補になる？

[新しい psql](../README.md#接続と再開) で次を実行します。1行が1商品、`price` が円単位の価格です。

```sql
CREATE TEMP TABLE product (id integer PRIMARY KEY, name text, price integer);
INSERT INTO product VALUES
  (1, 'ノート', 200), (2, '定規', 300), (3, '鉛筆', 100), (4, 'ペン', 200);
SELECT id, name, price FROM product;
```

4行が返ります。ここでは順番は保証されません。次は条件だけを加えます。

```sql
SELECT id, name, price FROM product WHERE price >= 200;
```

`WHERE` は1行ずつ条件を調べます。`>=` は200円も含むので鉛筆だけが外れます。`>` に変えたらどの行が残りますか？

<details>
<summary>境界の答え合わせ</summary>

`> 200` はちょうど200円の2件も除くため、300円の定規だけが残ります。

</details>

## 2. 同じ価格の行に順番を付ける

`ORDER BY` は左の列から比べます。価格は大きい順（`DESC`）、価格が同じときは番号の小さい順（`ASC`）です。

```sql
SELECT id, name, price FROM product
WHERE price >= 200
ORDER BY price DESC, id ASC;
```

| id | name | price |
|---:|---|---:|
| 2 | 定規 | 300 |
| 1 | ノート | 200 |
| 4 | ペン | 200 |

`price DESC` だけだとノートとペンの前後が決まりません。`id` は重複しないので、この表では2列目まで比べれば順番が決まります。

## 3. 先頭から2件を取る

```sql
SELECT id, name, price FROM product
WHERE price >= 200
ORDER BY price DESC, id ASC
LIMIT 2;
```

`LIMIT 2` は並んだ結果の先頭から最大2行を返します。定規とノートが出れば成功です。

**試してみる**　`OFFSET` は先頭から読み飛ばす行数です。並び順は変えずに2ページ目を取得してください。次に、1ページ目で `id ASC` だけを `id DESC` に変えたら2件目は何になるか予想します。

<details>
<summary>答え合わせ</summary>

```sql
SELECT id, name, price FROM product
WHERE price >= 200
ORDER BY price DESC, id ASC
LIMIT 2 OFFSET 2;
```

2件飛ばすのでペンだけが残ります。1ページ目の番号を降順にすると、200円の2件が入れ替わり、2件目がペンになります。ページ間でデータ自体が増減すれば、一意な順序でも `OFFSET` の境界は動きます。

</details>

[準備](00-setup.md) · [第2回　更新](02-returning.md)
