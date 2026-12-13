# 第7回　日付の条件を ON と WHERE のどちらに置く？

**目的**　商品ごとに2026年4月の販売件数と合計個数を出します。**4月に売れなかった商品も0件・0個で残す**ことが条件です。期間外の行だけがある場合と、そもそも行がない場合を比べます。

## 1. 必要な行を決める

[新しい psql](../README.md#接続と再開) で以下を実行します。`product` は1商品1行、`sale` は1回の販売につき1行です。`product_id` は商品番号、`sold_on` は販売日、`qty` はそのとき売れた個数です。

```sql
CREATE TEMP TABLE product (id integer PRIMARY KEY, name text);
CREATE TEMP TABLE sale (id integer PRIMARY KEY, product_id integer, sold_on date, qty integer);
INSERT INTO product VALUES (1, 'パン'), (2, '牛乳'), (3, '卵'), (4, 'チーズ');
INSERT INTO sale VALUES
  (11, 1, DATE '2026-04-01', 2),
  (12, 1, DATE '2026-04-30', 1),
  (13, 2, DATE '2026-04-02', 3),
  (14, 2, DATE '2026-05-01', 5),
  (15, 4, DATE '2026-03-31', 4);
```

合計個数の多い順、同じなら商品番号の小さい順にします。手で数えると次の4行です。

| 商品 | 件数 | 合計個数 | 見るところ |
|---|---:|---:|---|
| パン | 2 | 3 | 4月1日と30日の両方を含む |
| 牛乳 | 1 | 3 | 5月1日を含めない |
| 卵 | 0 | 0 | 販売の行がない |
| チーズ | 0 | 0 | 販売は3月だけ |

## 2. WHERE に書くと消える行を探す

`LEFT JOIN` は右側に相手がいなくても左の行を残します。まずは商品番号だけで結び、その後で販売日を絞ります。4月は「4月1日以上、5月1日未満」と書きます。月末が何日かを覚える必要がありません。

```sql
SELECT p.name, s.sold_on, s.qty
FROM product AS p
LEFT JOIN sale AS s ON s.product_id = p.id
WHERE s.sold_on >= DATE '2026-04-01'
  AND s.sold_on <  DATE '2026-05-01'
ORDER BY p.id, s.id;
```

残るのはパンが2行、牛乳が1行です。`WHERE` は結合後の行について、条件が真になるものだけを残します。

| 商品 | 番号で結んだ直後の販売日 | 消えた理由 |
|---|---|---|
| 卵 | NULL | 日付の比較結果が不明 |
| チーズ | 3月31日 | 比較結果が偽 |

**実験**　`WHERE` の2行を外して実行し、6行の中で消えた3行を探してください。もう1行はどの商品の販売でしょうか。

## 3. ON に移すと何が変わる？

今度は商品番号と期間の両方を、右の表から相手を探す条件にします。

```sql
SELECT p.name, s.sold_on, s.qty
FROM product AS p
LEFT JOIN sale AS s
  ON s.product_id = p.id
 AND s.sold_on >= DATE '2026-04-01'
 AND s.sold_on <  DATE '2026-05-01'
ORDER BY p.id, s.id;
```

| 商品 | 販売日 | 個数 |
|---|---|---:|
| パン | 2026-04-01 | 2 |
| パン | 2026-04-30 | 1 |
| 牛乳 | 2026-04-02 | 3 |
| 卵 | NULL | NULL |
| チーズ | NULL | NULL |

卵とチーズは、どちらも4月の相手がいないため1行ずつ残ります。牛乳は4月に1行見つかるので、5月の販売の代わりに空の行が増えることはありません。

## 4. 自分で5行を4商品にまとめる

手順3を出発点に、商品ごとに販売番号を数え、個数を合計してください。合計が空なら0にし、手順1の順に並べます。

<details>
<summary>ヒント</summary>

`GROUP BY` で商品ごとにまとめます。`COUNT(*)` と `COUNT(s.id)` のどちらを使うと、卵が0件になるでしょうか。`COALESCE(値, 0)` は値が `NULL` のときに0を返します。

</details>

<details>
<summary>答え合わせ</summary>

```sql
SELECT p.name, COUNT(s.id) AS sale_count, COALESCE(SUM(s.qty), 0) AS units
FROM product AS p
LEFT JOIN sale AS s
  ON s.product_id = p.id
 AND s.sold_on >= DATE '2026-04-01'
 AND s.sold_on <  DATE '2026-05-01'
GROUP BY p.id, p.name
ORDER BY units DESC, p.id ASC;
```

販売番号がある行だけを数えると、卵とチーズは0件です。`SUM` の結果を0に変えられるのは、集計する組が残っているからです。

手順2の `WHERE` に `OR s.id IS NULL` を足しても、戻るのは卵だけです。チーズは3月の販売番号15が入っているので、その条件にも合いません。

</details>

<details>
<summary>発展　月を変えて使えるようにする</summary>

PostgreSQL の `PREPARE` で日付を一つ受け取る文を作れます。`$1` に対象月の初日を渡し、翌月の初日を計算します。

```sql
PREPARE month_bounds(date) AS
SELECT $1 AS first_day, ($1 + INTERVAL '1 month')::date AS next_month;
EXECUTE month_bounds(DATE '2026-02-01');
DEALLOCATE month_bounds;
```

結果は2月1日と3月1日です。集計にも使うなら、手順4の開始日と終了日をこの二つの式に置き換えて文を準備します。

</details>

## 5. 条件を変えて試す

手順4の対象期間を5月1日以上・6月1日未満に変更します。先頭の商品と、残り3件の順を予想して実行してください。

<details>
<summary>5月の結果</summary>

牛乳（1件・5個）が先頭です。残りはすべて0件・0個で、商品番号順にパン、卵、チーズです。

</details>

**見直すときの問い**　条件に合う相手がいなくても左側の行を残したいですか？ それなら相手を選ぶ条件を `ON` に置きます。結合後の行自体を除外したいときは `WHERE` を使います。

[第3回　結合と集計](03-left-join.md) · [第6回　インデックス](06-indexes.md) · [応用問題](../review.md)
