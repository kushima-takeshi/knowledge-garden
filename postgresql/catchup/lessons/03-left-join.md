# 第3回　記録が0件の教材も一覧に載せる

**25分**（予想 5分 → 実行 15分 → 説明 5分）  
**終了したら**: 未学習の教材を残したまま、回数0・合計0分を返せる。`COUNT(*)` と `COUNT(s.id)` の違いを言える。  
**前提**: [開始時のデータ](00-setup.md#start-data)。Docker入門には記録がありません。

この回が、教材全体のゴールです。教材ごとの学習回数を、記録のない教材も含めて返します。

## 見る

まずは集計せず、結合直後の行を見ます。何行になり、Docker入門の `minutes` はどうなるか、実行前に書いてください。

```sql
SELECT r.id, r.title, s.minutes
FROM resource AS r
LEFT JOIN study_session AS s ON s.resource_id = r.id
ORDER BY r.id, s.id;
```

<details>
<summary>答え合わせ（予想を書いてから開く）</summary>

結果は6行です。SQL基礎と Java設計が2行ずつ、DB設計が1行です。Docker入門も1行残り、その `minutes` は `NULL`（対応する記録がない状態）です。psql の標準表示では空欄に見えます。

`LEFT JOIN` を `INNER JOIN` に変えると、Docker入門の行は消えます。

</details>

## 手を動かす

各教材について「何回・計何分」を出してください。Docker入門は **0回・0分** が必要です。SQL を書く前に、数える対象を決めてください。左の行そのものか、右の記録の ID か。足せる値が一つもないとき、`SUM` は何を返すか。

期待する結果は次のとおりです。自分の SQL の結果と突き合わせてください。

| id | 教材 | 回数 | 合計分 |
|---:|---|---:|---:|
| 1 | SQL基礎 | 2 | 40 |
| 2 | Java設計 | 2 | 50 |
| 3 | Docker入門 | 0 | 0 |
| 4 | DB設計 | 1 | 30 |

<details>
<summary>答え合わせ（自分の SQL を実行してから開く）</summary>

```sql
SELECT r.id, r.title,
       COUNT(s.id) AS session_count,
       COALESCE(SUM(s.minutes), 0) AS total_minutes
FROM resource AS r
LEFT JOIN study_session AS s ON s.resource_id = r.id
GROUP BY r.id, r.title
ORDER BY r.id;
```

`GROUP BY` は、同じ教材の行を一組にまとめます。`COUNT(*)` はその組の行をすべて数えるので、記録のない Docker入門が1回になります。`COUNT(s.id)` は、右表の ID が入っている行だけを数えます。`SUM` は足せる値が一つもないと `NULL` を返すので、`COALESCE` で 0 にします。

</details>

### もう1か所変える

合計40分以上の教材だけを表示してください。絞り込みは、行をまとめる前と後のどちらに置きますか。

<details>
<summary>答え合わせ（予想を書いてから開く）</summary>

`GROUP BY` と `ORDER BY` の間に `HAVING SUM(s.minutes) >= 40` を追加します。残るのは SQL基礎と Java設計です。

`WHERE` は集計前の行、`HAVING` は集計後の組を絞ります。

</details>

## 持ち帰る

本を閉じて、次を言う。

> 記録のない教材を残すのは `LEFT JOIN`。0回にするには右表の主キーを `COUNT` する。合計が空なら `SUM` は `NULL` なので、0にしたければ `COALESCE` する。組の合計で絞るのは `HAVING`。

[第2回　更新](02-returning.md) · [第4回　制約](04-constraints.md)
