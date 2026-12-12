# 仕上げ　4月に学習しなかった教材も返す

**約25分** ・ [開始時のデータ](00-setup.md#start-data) ・ [第3回の集計](03-left-join.md)を使います。

第3回では全期間を合計しました。今度は画面で「4月」を選びます。Java設計の合計は50分から40分に変わり、DB設計は30分から0分になります。**変えたいのは集計する記録の範囲です。画面に出す教材は4件のままです。**

## 1. 画面で確認する4行を決める

`GET /resources/summary?month=2026-04` は、全教材について4月の学習回数と合計分を返します。合計分の降順、同点なら教材 ID の昇順です。

今回は API の中で使う SQL を psql で試します。特に下の2件がどうなるかに注目してください。

| 順位 | 教材 | 4月の回数 | 4月の合計分 | この行で確かめること |
|---:|---|---:|---:|---|
| 1 | SQL基礎 | 2 | 40 | 25分と15分の合計。同点のときは ID 順 |
| 2 | Java設計 | 1 | 40 | 5月1日の10分は含めない |
| 3 | Docker入門 | 0 | 0 | 記録のない教材も返す |
| 4 | DB設計 | 0 | 0 | 記録が期間外だけの教材も返す |

## 2. まず、2件が消える現象を再現する

4月は「4月1日以上、5月1日未満」です。`DATE` は単なる文字列を日付として扱うための指定です。翌月初日を境界にすれば、月末が何日かを調べずに済みます。

第1回で使った `WHERE` で日付を絞ってみます。次は **原因を調べるための途中の SQL** です。まだ合計せず、記録を1行ずつ表示します。

```sql
SELECT r.title, s.studied_on, s.minutes
FROM resource AS r
LEFT JOIN study_session AS s ON s.resource_id = r.id
WHERE s.studied_on >= DATE '2026-04-01'
  AND s.studied_on <  DATE '2026-05-01'
ORDER BY r.id, s.id;
```

SQL基礎が2行、Java設計が1行。3行を教材ごとにまとめても2教材しかありません。どの時点で残りの教材が消えたのでしょう。

| 教材 | 教材番号でつないだ直後の日付 | `WHERE` で4月だけ残すと |
|---|---|---|
| Docker入門 | 記録がないので `NULL` | 日付の判定が真にならず、行が消える |
| DB設計 | 3月31日 | 4月の範囲外なので、行が消える |

`WHERE` は結合した後の**行全体**を取り除きます。ここで消えた教材を `COALESCE` で復活させることはできません。

## 3. 記録を結び付ける条件に日付を入れる

今度は「教材番号が同じ、かつ4月に学習した」という組だけを探すように、日付条件を `ON` に移します。該当する記録が見つからない場合に `LEFT JOIN` がどちらの表を残すか、思い出してみましょう。

```sql
SELECT r.title, s.studied_on, s.minutes
FROM resource AS r
LEFT JOIN study_session AS s
       ON s.resource_id = r.id
      AND s.studied_on >= DATE '2026-04-01'
      AND s.studied_on <  DATE '2026-05-01'
ORDER BY r.id, s.id;
```

結果は **5行**。先ほどの3行に、Docker入門とDB設計が1行ずつ戻ります。右側の日付と時間は両方とも `NULL` です。ここまで来れば第3回で見た形です。

## 4. 自分で5行を4教材にまとめる

手順3をもとに、記録番号を数える式、時間を合計する式、教材ごとにまとめる句を足してください。最後に、第1回と同じように同点の順序まで決めます。完成したら手順1の表と比べます。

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

**なぜ `WHERE` に `OR s.id IS NULL` を足すだけでは足りない？** それで戻るのは Docker入門だけです。DB設計には3月31日の記録があり、その記録の ID は空ではありません。`ON` に日付を含めれば、4月の記録がない時点でどちらも同じ扱いになります。

</details>

<details>
<summary>発展　Java の API では月の境界をどう渡す？</summary>

API が受け取った月から、開始日と翌月の初日を Java の `LocalDate` で作ります。SQL 内の二つの日付リテラルを `?` に置き換え、JDBC の `PreparedStatement` に順に渡します。この `COUNT` と整数列の `SUM` は PostgreSQL では `bigint` を返すため、回数と合計分は Java の `long` にできます。

```java
YearMonth month = YearMonth.parse("2026-04");
statement.setObject(1, month.atDay(1));
statement.setObject(2, month.plusMonths(1).atDay(1));
```

</details>

## 5. 月を変えて、同じ考え方を試す

SQL の形はそのまま、対象期間だけを5月1日以上・6月1日未満に替えて実行してください。先頭の教材と、残り3件の順番を、実行前に書いてください。

<details>
<summary>答え合わせ（5月の予想を書いてから開く）</summary>

先頭は Java設計（1回・10分）です。残りは合計0分なので ID の昇順で、SQL基礎、Docker入門、DB設計です。

4月と5月の違いを、期間の端、外部結合、集計、並び順の四つで説明できれば、この教材のゴールに届いています。

</details>

## 持ち帰る

最初に消えた2教材について、「記録が一度もない」と「今月だけ記録がない」をどちらも表示できる理由を、自分の言葉で説明してみてください。

> 期間外の記録しかない教材を残すには、日付条件を `LEFT JOIN` の `ON` に置く。期間は開始日以上、翌月の初日未満で切る。同点は教材 ID で並べる。

[第6回　インデックス](06-indexes.md) · [復習](../review.md)
