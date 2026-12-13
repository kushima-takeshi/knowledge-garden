# 第6回　LIMIT 5 なら、読むのも5行？

**目的**　注文10万件から顧客42の最新5件を選びます。返る行数と、DB が調べた行数を区別し、インデックス（索引）を作る前後で探し方を比べます。

[新しい psql](../README.md#接続と再開) で始めます。この回だけでデータを作れます。1行が1注文です。顧客番号は `customer_id`、注文日は `ordered_on`、同じ日なら注文番号 `id` が大きい順です。

## 1. 検索の違いが見える大きさの表を作る

小さな表では全行を読むコストが小さく、インデックスの差が見えにくいので、同じ接続の中に使い捨ての10万行を作ります。下の SQL は、**同じ psql の画面で上から**実行してください。別の接続からは、この一時テーブルは見えません。

`generate_series` が1〜100000の連番 `n` を作ります。`n % 1000` は1000で割った余りです。42、1042、2042…が同じ顧客42に割り当てられます。`n / 1000` は整数同士の割り算で、商を開始日からの日数として使います。

```sql
CREATE TEMP TABLE order_bench AS
SELECT n AS id,
       n % 1000 AS customer_id,
       DATE '2026-01-01' + (n / 1000) AS ordered_on
FROM generate_series(1, 100000) AS g(n);

ANALYZE order_bench;
```

末尾の `ANALYZE` は、DB が検索方法を選ぶための統計を集めます。

## 2. まず、返す5件を確認する

```sql
SELECT id, ordered_on
FROM order_bench
WHERE customer_id = 42
ORDER BY ordered_on DESC, id DESC
LIMIT 5;
```

先頭の ID は `99042`、続いて `98042`、`97042`、`96042`、`95042` です。この結果だけでは、残りの行をどれだけ読んだかは分かりません。

## 3. DB の探し方を表示する

さきほどの検索に1行を足します。`EXPLAIN` は処理の手順（実行計画）を表示します。括弧内の `ANALYZE` を付けると実際に検索も行い、`BUFFERS` でデータの読み取り状況も表示します。ここでは読み取り専用の `SELECT` を使います。

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, ordered_on
FROM order_bench
WHERE customer_id = 42
ORDER BY ordered_on DESC, id DESC
LIMIT 5;
```

実行計画が別画面に開いたら、読み終えたところで `q` を押して psql に戻れます。次の3行を、字下げの深い方から上へ読みます。実際の表示では各行に時間やコストが付きます。

```text
Limit            ← 最後に5件を返す
  Sort           ← 新しい順に上位を選ぶ
    Seq Scan     ← 表を順に調べ、顧客42の行を通す
```

`Seq Scan` の付近にある `Rows Removed by Filter` を探してください。99,900行を除外して100行が通れば、調べたのは計10万行です。`LIMIT 5` だけでは、新しい5件が表のどこにあるかを判定できません。

## 4. 探したい順にインデックスを作る

まず `customer_id` で顧客42の範囲へ移動できるようにし、その中で `ordered_on`、`id` の順に大きい値から並べます。これなら新しい順に先頭から5件読めば済みます。

インデックスを作り、同じ `SELECT` の計画をもう一度取ります。作成前と比べて、次の三つがどう変わるか書いてから、答え合わせを開いてください。

- どこから読むか（全表か、索引か）
- 独立した並べ替え（`Sort`）があるか
- 何行を扱ってから5件にしているか

```sql
CREATE INDEX order_bench_latest_idx
ON order_bench (customer_id, ordered_on DESC, id DESC);
```

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, ordered_on
FROM order_bench
WHERE customer_id = 42
ORDER BY ordered_on DESC, id DESC
LIMIT 5;
```

<details>
<summary>答え合わせ（二つの計画を見比べてから開く）</summary>

| 観察箇所 | インデックス作成前の典型例 | 作成後の典型例 |
|---|---|---|
| どこから読むか | Seq Scan で表全体を調べ、Filter で絞る | Index Scan または Index Only Scan の Index Cond で対象顧客を探す |
| 並べ替え | Sort で日付と ID の順に並べる | 索引の並び順を使い、独立した Sort を省ける |
| 何行扱うか | 10万行を調べて該当100行から5行を選ぶ | 対象顧客の先頭5件で読み取りを終えられる |

先頭列は、等価条件で絞る `customer_id` です。続く列は、検索結果の並び順です。計画は環境や統計によって変わります。見る順番は、スキャンの種類と `Sort` の有無、その次に `actual ... rows=` と `Rows Removed by Filter` です。後者はフィルターで除外した行数です。1回だけのミリ秒差は、キャッシュにも左右されます。

索引はデータ更新時にも維持が必要です。追加する列と順序は、実際に速くしたい SQL を起点に決めます。

</details>

確認が終われば `DROP TABLE pg_temp.order_bench;` で片付けられます。接続を閉じても、一時テーブルは消えます。

## 持ち帰る

**確認問題**　今度は顧客を問わず、全顧客を通して最新の5件が必要です。先頭が `customer_id` の索引で、先頭5件だけを取り出せばよいでしょうか。

<details>
<summary>索引の先頭にどんな行があるか</summary>

顧客ごとに分かれているため、先頭の顧客以外にもっと新しい日付があり得ます。この検索では `(ordered_on DESC, id DESC)` の並びが候補です。実際に追加する前に、検索の頻度と更新の負担も考えます。

</details>

> 特定の顧客の最新5件を速くする複合インデックスは、先頭を顧客番号にし、続けて一覧の日付と ID の順に並べる。計画ではスキャンの種類、`Sort` の有無、実際に読んだ行数を見る。

[第5回　トランザクション](05-transactions.md) · [第7回　期間を指定した集計](07-month-summary.md)
