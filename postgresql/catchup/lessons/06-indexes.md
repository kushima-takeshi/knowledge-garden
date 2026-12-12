# 第6回　最新の記録5件に必要なインデックス

**25分**（予想 5分 → 実行 15分 → 説明 5分）  
**終了したら**: 同じ検索の実行計画を、インデックスの前後で比較できる。複合インデックスの先頭列を、検索条件から決められる。  
**前提**: 第5回のあとも、[開始時のデータ](00-setup.md#start-data) のままで構いません。この回の表は接続を閉じると消える一時テーブルです。

5行の表では全行を読むコストが小さく、インデックスの差が見えにくいので、同じ接続の中に使い捨ての10万行を作ります。下の SQL は、**同じ psql の画面で上から**実行してください。別の接続からは、この一時テーブルは見えません。

## 見る

先に、この検索が必要とする並びを言葉にしてください。「教材 ID が 42 の行だけを、学習日の新しい順、同じ日なら ID の大きい順に、5件」。

```sql
CREATE TEMP TABLE session_bench AS
SELECT n AS id,
       n % 1000 AS resource_id,
       DATE '2026-01-01' + (n / 1000) AS studied_on
FROM generate_series(1, 100000) AS g(n);

ANALYZE session_bench;
```

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, studied_on
FROM session_bench
WHERE resource_id = 42
ORDER BY studied_on DESC, id DESC
LIMIT 5;
```

`generate_series` で連番を作り、1教材あたり100件になるように割り当てています。`ANALYZE` は、プランナが行数などを見積もるための統計を集めます。`EXPLAIN (ANALYZE, BUFFERS)` は対象の SQL を実際に実行し、行数や読み取ったブロック数も表示します。出力は、このあと比べるので画面に残してください。

## 手を動かす

インデックスを作り、同じ `SELECT` の計画をもう一度取ります。作成前と比べて、次の三つがどう変わるか書いてから、答え合わせを開いてください。

- どこから読むか（全表か、索引か）
- 独立した並べ替え（`Sort`）があるか
- 何行を扱ってから5件にしているか

```sql
CREATE INDEX session_bench_latest_idx
ON session_bench (resource_id, studied_on DESC, id DESC);
```

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, studied_on
FROM session_bench
WHERE resource_id = 42
ORDER BY studied_on DESC, id DESC
LIMIT 5;
```

<details>
<summary>答え合わせ（二つの計画を見比べてから開く）</summary>

| 観察箇所 | インデックス作成前の典型例 | 作成後の典型例 |
|---|---|---|
| どこから読むか | Seq Scan で表全体を調べ、Filter で絞る | Index Scan または Index Only Scan の Index Cond で対象教材を探す |
| 並べ替え | Sort で日付と ID の順に並べる | 索引の並び順を使い、独立した Sort を省ける |
| 何行扱うか | 10万行を調べて該当100行から5行を選ぶ | 対象教材の先頭5件で読み取りを終えられる |

先頭列は、等価条件で絞る `resource_id` です。続く列は、API の並び順です。計画は環境や統計によって変わります。見る順番は、スキャンの種類と `Sort` の有無、その次に `actual ... rows=` と `Rows Removed by Filter` です。後者はフィルターで除外した行数です。1回だけのミリ秒差は、キャッシュにも左右されます。

索引はデータ更新時にも維持が必要です。追加する列と順序は、実際に速くしたい SQL を起点に決めます。

</details>

確認が終われば `DROP TABLE session_bench;` で片付けられます。接続を閉じても、一時テーブルは消えます。

## 持ち帰る

本を閉じて、次を言う。

> 特定の教材の最新5件を速くする複合インデックスは、先頭を教材 ID にし、続けて一覧の日付と ID の順に並べる。計画ではスキャンの種類、`Sort` の有無、実際に読んだ行数を見る。

[第5回　トランザクション](05-transactions.md) · [仕上げ](07-month-summary.md)
