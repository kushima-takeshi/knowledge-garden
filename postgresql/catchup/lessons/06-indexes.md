# 第6回　最新の記録5件に必要なインデックス

**約25分** ・ psql 一つで完結 ・ 教材4件の表は変更しません。

教材の詳細画面を開くたび、最近の学習記録を5件表示します。第1回と同じように `LIMIT 5` を付ければ、画面に返るのは5件です。では、**DB が調べる行も5件で済むでしょうか。**

今日は同じ検索の実行計画を2回比べます。1回目は手掛かりのない表、2回目は教材番号と日付の順に並べた索引（インデックス）がある表です。結果の5件は同じでも、探す手間がどう変わるかを見ます。

## 1. 検索の違いが見える大きさの表を作る

5行の表では全行を読むコストが小さく、インデックスの差が見えにくいので、同じ接続の中に使い捨ての10万行を作ります。下の SQL は、**同じ psql の画面で上から**実行してください。別の接続からは、この一時テーブルは見えません。

`generate_series` が1〜100000の連番 `n` を作ります。`n % 1000` は1000で割った余りです。42、1042、2042…が同じ教材42に割り当てられます。`n / 1000` は整数同士の割り算で、商を開始日からの日数として使います。

```sql
CREATE TEMP TABLE session_bench AS
SELECT n AS id,
       n % 1000 AS resource_id,
       DATE '2026-01-01' + (n / 1000) AS studied_on
FROM generate_series(1, 100000) AS g(n);

ANALYZE session_bench;
```

末尾の `ANALYZE` は、DB が検索方法を選ぶための統計を集めます。

## 2. まず、返す5件を確認する

```sql
SELECT id, studied_on
FROM session_bench
WHERE resource_id = 42
ORDER BY studied_on DESC, id DESC
LIMIT 5;
```

先頭の ID は `99042`、続いて `98042`、`97042`、`96042`、`95042` です。この結果だけでは、残りの行をどれだけ読んだかは分かりません。

## 3. DB の探し方を表示する

さきほどの検索に1行を足します。`EXPLAIN` は処理の手順（実行計画）を表示します。括弧内の `ANALYZE` を付けると実際に検索も行い、`BUFFERS` でデータの読み取り状況も表示します。ここでは読み取り専用の `SELECT` を使います。

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, studied_on
FROM session_bench
WHERE resource_id = 42
ORDER BY studied_on DESC, id DESC
LIMIT 5;
```

実行計画が別画面に開いたら、読み終えたところで `q` を押して psql に戻れます。次の3行を、字下げの深い方から上へ読みます。実際の表示では各行に時間やコストが付きます。

```text
Limit            ← 最後に5件を返す
  Sort           ← 新しい順に上位を選ぶ
    Seq Scan     ← 表を順に調べ、教材42の行を通す
```

`Seq Scan` の付近にある `Rows Removed by Filter` を探してください。99,900行を除外して100行が通れば、調べたのは計10万行です。`LIMIT 5` だけでは、新しい5件が表のどこにあるかを判定できません。

## 4. 探したい順にインデックスを作る

まず `resource_id` で教材42の範囲へ移動できるようにし、その中で `studied_on`、`id` の順に大きい値から並べます。これなら新しい順に先頭から5件読めば済みます。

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

確認が終われば `DROP TABLE pg_temp.session_bench;` で片付けられます。接続を閉じても、一時テーブルは消えます。

## 持ち帰る

**確認問題**　今度は教材を問わず、全教材を通して最新の5件が必要です。先頭が `resource_id` の索引で、先頭5件だけを取り出せばよいでしょうか。

<details>
<summary>索引の先頭にどんな行があるか</summary>

教材ごとに分かれているため、先頭の教材以外にもっと新しい日付があり得ます。この検索では `(studied_on DESC, id DESC)` の並びが候補です。実際に追加する前に、検索の頻度と更新の負担も考えます。

</details>

> 特定の教材の最新5件を速くする複合インデックスは、先頭を教材 ID にし、続けて一覧の日付と ID の順に並べる。計画ではスキャンの種類、`Sort` の有無、実際に読んだ行数を見る。

[第5回　トランザクション](05-transactions.md) · [仕上げ](07-month-summary.md)
