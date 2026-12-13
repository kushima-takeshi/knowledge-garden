# 第4回　制約で0と未入力を別々に防ぐ

**目的**　注文を1件入れるには、登録済みの商品番号と1以上の数量が必要です。どの経路から登録してもこの条件が守られるよう、表にルール（制約）を付けます。

## 1. 受け付ける値を決める

[新しい psql](../README.md#接続と再開) で実行します。商品はノート1種類、注文はまだ0件です。`quantity` は1件の注文で買う個数です。

```sql
CREATE TEMP TABLE product (
  id integer PRIMARY KEY,
  name text NOT NULL UNIQUE
);
CREATE TEMP TABLE orders (
  id integer PRIMARY KEY,
  product_id integer NOT NULL REFERENCES product(id),
  quantity integer NOT NULL CHECK (quantity > 0)
);
INSERT INTO product VALUES (1, 'ノート');
```

psql で `\d orders` と `\d product` を1行ずつ実行します。末尾のセミコロンは不要です。定義のどこに次のルールがあるか探します。

| 制約 | この例で守ること |
|---|---|
| PRIMARY KEY | 各行の番号に重複と未入力を許さない |
| FOREIGN KEY（REFERENCES） | 注文が指す商品番号が商品の表に存在する |
| UNIQUE | 商品名を重複させない |
| CHECK | 数量が正の数という条件に反する値を拒む |
| NOT NULL | 値が欠けた行を拒む |

## 2. 一つずつ条件を破ってみる

まず正しい注文を入れます。番号10の注文は商品1を2個買います。

```sql
INSERT INTO orders VALUES (10, 1, 2);
```

次は**エラーが出れば成功**です。通常の psql で `BEGIN` を付けず、1文ずつ実行します。各文について、直すべき列を予想してください。

```sql
INSERT INTO orders VALUES (11, 1, 0);
```

```sql
INSERT INTO orders VALUES (12, 99, 2);
```

```sql
INSERT INTO product VALUES (2, 'ノート');
```

```sql
INSERT INTO orders VALUES (10, 1, 3);
```

<details>
<summary>どのルールに違反した？</summary>

| 入力 | エラーの手掛かり | 理由 |
|---|---|---|
| 数量0 | check constraint | 0は正の数ではない |
| 商品99 | foreign key constraint | 商品99がない |
| 商品2 | unique constraint | ノートという名前がすでにある |
| 注文10 | orders_pkey | 注文番号10は使用済み |

失敗した行は追加されません。`SELECT * FROM orders;` で残っているのは最初の `10 | 1 | 2` だけです。

</details>

## 3. 未入力はどこで止まる？

`0` は数値、`NULL` は値がない状態です。比較の結果がどう違うか実行します。`::integer` は整数型の指定、`IS UNKNOWN` は判定が不明かを調べる式です。

```sql
SELECT 0 > 0 AS zero_ok, (NULL::integer > 0) IS UNKNOWN AS missing_is_unknown;
```

`f | t` と出ます。0が正という判定は偽。未入力が正かどうかの判定は不明です。次の文も失敗します。エラー文を見て、どの制約が止めたか確かめてください。

```sql
INSERT INTO orders VALUES (13, 1, NULL);
```

**試してみる**　`CHECK (quantity > 0)` だけで未入力も防げるでしょうか。

<details>
<summary>答えと切り分け用の実験</summary>

防げません。`CHECK` は式が偽のときだけ拒否します。不明なら通るため、上のエラーは `NOT NULL` によるものです。確認用にその制約を外した別の表を作ると、次の行は入ります。

```sql
CREATE TEMP TABLE check_only (quantity integer CHECK (quantity > 0));
INSERT INTO check_only VALUES (NULL);
SELECT COUNT(*), COUNT(quantity) FROM check_only;
```

結果は `1 | 0` です。行は1件、数量が入った行は0件です。

</details>

## 4. 自分で列を定義する

数量は必須で1〜100個、両端を含むものとします。新しい表に書く数量列の定義を考えてください。

<details>
<summary>定義の例</summary>

`quantity integer NOT NULL CHECK (quantity BETWEEN 1 AND 100)`。未入力を拒む条件と、範囲を検査する条件を分けています。

</details>

[第3回　結合と集計](03-left-join.md) · [第5回　トランザクション](05-transactions.md)
