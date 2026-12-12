# 仕上げ　4月に学習しなかった教材も返す

**25分**（予想 5分 → 実行 15分 → 説明 5分）  
**終了したら**: 期間の端、記録のない教材、期間外だけの教材を、一つの SQL で説明できる。  
**前提**: [開始時のデータ](00-setup.md#start-data)。第5回でレベルを戻してあれば、件数は開始時のままです。

## 仕様

`GET /resources/summary?month=2026-04` は、全教材について4月の学習回数と合計分を返します。合計分の降順、同点なら教材 ID の昇順です。

先に SQL を書き、実行結果が次の表と一致するか確認してください。

| 順位 | 教材 | 4月の回数 | 4月の合計分 | この行で確かめること |
|---:|---|---:|---:|---|
| 1 | SQL基礎 | 2 | 40 | 25分と15分の合計。同点のときは ID 順 |
| 2 | Java設計 | 1 | 40 | 5月1日の10分は含めない |
| 3 | Docker入門 | 0 | 0 | 記録のない教材も返す |
| 4 | DB設計 | 0 | 0 | 記録が期間外だけの教材も返す |

**ヒント.** 全教材が左の表です。右の表から結び付けたい行には、三つの条件があります。教材 ID が一致する、開始日以降である、翌月の初日より前である。

<details>
<summary>答え合わせ（自分の SQL を実行してから開く）</summary>

```sql
SELECT r.id, r.title,
       COUNT(s.id) AS session_count,
       COALESCE(SUM(s.minutes), 0) AS total_minutes
FROM resource AS r
LEFT JOIN study_session AS s
       ON s.resource_id = r.id
      AND s.studied_on >= DATE '2026-04-01'
      AND s.studied_on <  DATE '2026-05-01'
GROUP BY r.id, r.title
ORDER BY total_minutes DESC, r.id ASC;
```

日付条件を `ON` に置く理由を、DB設計で見ます。`ON` に日付があれば、4月の右の行が見つからないため、`LEFT JOIN` は DB設計を残します。ID だけで結合し、日付条件を `WHERE` に移すと、3月31日の記録といったん結び付いたあと、その行が除かれます。ここで `OR s.id IS NULL` を足しても、3月の記録には ID があるため、DB設計は戻りません。期待値の末尾2行が、似て見える SQL を見分けます。

API が受け取った月から、開始日と翌月の初日を Java の `LocalDate` で作ります。SQL 内の二つの日付リテラルを `?` に置き換え、JDBC の `PreparedStatement` に順に渡します。この `COUNT` と整数列の `SUM` は PostgreSQL では `bigint` を返すため、回数と合計分は Java の `long` にできます。

```java
YearMonth month = YearMonth.parse("2026-04");
statement.setObject(1, month.atDay(1));
statement.setObject(2, month.plusMonths(1).atDay(1));
```

</details>

## 1か所変える

SQL の形はそのまま、対象期間だけを5月1日以上・6月1日未満に替えて実行してください。先頭の教材と、残り3件の順番を、実行前に書いてください。

<details>
<summary>答え合わせ（5月の予想を書いてから開く）</summary>

先頭は Java設計（1回・10分）です。残りは合計0分なので ID の昇順で、SQL基礎、Docker入門、DB設計です。

4月と5月の違いを、期間の端、外部結合、集計、並び順の四つで説明できれば、この教材のゴールに届いています。

</details>

## 持ち帰る

本を閉じて、次を言う。

> 期間外の記録しかない教材を残すには、日付条件を `LEFT JOIN` の `ON` に置く。期間は開始日以上、翌月の初日未満で切る。同点は教材 ID で並べる。

[第6回　インデックス](06-indexes.md) · [復習](../review.md)
