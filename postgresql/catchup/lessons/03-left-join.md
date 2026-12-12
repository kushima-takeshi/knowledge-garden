# 第3回　未学習なのに「1回」と出るのはなぜ？

**約25分** ・ [開始時のデータ](00-setup.md#start-data) ・ psql で実行

教材一覧に「何回、合計何分勉強したか」を表示します。今は月を絞らず、全期間で考えます。今日追いかけるのはこの2件です。

- **SQL基礎**には25分と15分の記録があります。画面では1行にまとめて **2回・40分** と表示します。
- **Docker入門**には記録がありません。これも画面に残して **0回・0分** と表示します。

どちらも同じ SQL で返せるように、**①教材と記録をつなぐ → ②教材ごとにまとめる → ③空の集計を整える** の順で進めます。

## 1. 記録がある教材をつないでみる

`resource` には教材名がありますが、時間は入っていません。`study_session` には時間がありますが、教材名はありません。2つの表で共通の教材番号を探します。

```sql
SELECT r.id, r.title, s.id AS session_id, s.minutes
FROM resource AS r
INNER JOIN study_session AS s ON s.resource_id = r.id
ORDER BY r.id, s.id;
```

- `AS r` は教材の表に付けた短い名前です。`s` は記録の表です。
- `r.id` は教材番号、`s.id` は記録番号。記録側で教材を指す列は `s.resource_id` です。
- `ON` で、どの組み合わせを1行にするかを決めています。`INNER JOIN` では条件に合う組だけが返ります。

結果は5行。SQL基礎は2行あります。**Docker入門は何行ありますか？** 教材番号3の記録は1件もないため、組ができず、一覧から消えました。

<a id="joined"></a>

## 2. 左側の教材を必ず残す

`INNER` を `LEFT` に変えます。`FROM` に書いた教材の表が「左」です。右側に相手がいないときも、左側の行を残してくれます。

```sql
SELECT r.id, r.title, s.id AS session_id, s.minutes
FROM resource AS r
LEFT JOIN study_session AS s ON s.resource_id = r.id
ORDER BY r.id, s.id;
```

| r.id | r.title | session_id | minutes |
|---:|---|---:|---:|
| 1 | SQL基礎 | 1 | 25 |
| 1 | SQL基礎 | 2 | 15 |
| 2 | Java設計 | 3 | 40 |
| 2 | Java設計 | 4 | 10 |
| 3 | Docker入門 | NULL | NULL |
| 4 | DB設計 | 5 | 30 |

5行から6行に増えました。psql で空欄に見えるところは `NULL` です。**Docker入門の行はありますが、記録番号はありません。** この違いが次の集計で効いてきます。

## 3. 行を数える場合と、記録番号を数える場合を比べる

画面には1教材につき1行だけ出したいので、`GROUP BY` で同じ教材番号と名前の行を一組にします。まずは2種類の数え方を横に並べてみましょう。

```sql
SELECT r.id, r.title,
       COUNT(*) AS joined_rows,
       COUNT(s.id) AS session_count,
       SUM(s.minutes) AS total_minutes
FROM resource AS r
LEFT JOIN study_session AS s ON s.resource_id = r.id
GROUP BY r.id, r.title
ORDER BY r.id;
```

| 教材 | 組の行数 `COUNT(*)` | 記録数 `COUNT(s.id)` | 合計 `SUM(s.minutes)` |
|---|---:|---:|---:|
| SQL基礎 | 2 | 2 | 40 |
| Java設計 | 2 | 2 | 50 |
| Docker入門 | **1** | **0** | **NULL** |
| DB設計 | 1 | 1 | 30 |

手順2の表に戻ると、Docker入門の組には確かに1行あります。`COUNT(*)` はその行を数えます。`COUNT(s.id)` は記録番号が入った行だけを数えるので、欲しかった0回になります。

残る問題は合計です。`SUM` に渡す数値が一つもないと、結果は `NULL` になります。画面には数字の0を渡したいので、次で仕上げます。

## 4. 自分で一覧を仕上げる

手順3の SQL から `joined_rows` の列を外し、`SUM(s.minutes)` を `COALESCE(SUM(s.minutes), 0)` に変えてください。`COALESCE` は左から順に見て、最初の `NULL` でない値を返します。

<details>
<summary>完成形と、確認する2行</summary>

```sql
SELECT r.id, r.title,
       COUNT(s.id) AS session_count,
       COALESCE(SUM(s.minutes), 0) AS total_minutes
FROM resource AS r
LEFT JOIN study_session AS s ON s.resource_id = r.id
GROUP BY r.id, r.title
ORDER BY r.id;
```

SQL基礎は `2 | 40` のまま、Docker入門は `0 | 0` になります。元の表に0分の記録を追加する必要はありません。ここで整えたのは表示用の集計結果です。

</details>

## 5. 応用　合計40分以上の教材を探す

SQL基礎は25分と15分です。`WHERE s.minutes >= 40` と書くと、この2行はどうなりますか。合計してから判定する方法を考えてください。

<details>
<summary>どのタイミングで絞るか</summary>

どちらの行も40分未満なので、合計する前に消えます。手順4の `GROUP BY` と `ORDER BY` の間に `HAVING SUM(s.minutes) >= 40` を挟むと、教材ごとに合計を出してから絞れます。残るのは SQL基礎（40分）と Java設計（50分）です。

</details>

## 持ち帰る

「一覧から消える」「1回と出る」「合計が空欄になる」の3つを、それぞれどこで直したか説明してみてください。迷ったら [6行の表](#joined) に戻り、教材名と記録番号を別々に数えてみます。

[第2回　更新](02-returning.md) · [第4回　制約](04-constraints.md) · [月別集計へ進む](07-month-summary.md)
