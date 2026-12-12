# 第5回　追加とレベル更新を一緒に確定する

**25分**（予想 5分 → 実行 15分 → 説明 5分）  
**終了したら**: 二つの変更をまとめて取り消せる。別の接続から未確定の変更が見えないことと、同じ行の更新が待つことを説明できる。  
**前提**: [開始時のデータ](00-setup.md#start-data)。SQL基礎はレベル2、記録2件です。手順Bの最後でレベルを2に戻します。ずれたら [sql/init.sql](../sql/init.sql) を再実行します。

仕様は「SQL基礎の学習を終えたら、20分の記録を追加し、レベルを2から3に上げる」です。2文のうち片方だけ残ると、履歴と現在のレベルが食い違います。`BEGIN` から `COMMIT` までを一つのトランザクションにすると、変更をまとめて確定できます。

## 手を動かす A　取り消す

保存直前にユーザーが取り消した状況です。二つの `SELECT` で、レベルと SQL基礎の記録件数がどう変わるか、実行前に書いてください。

```sql
BEGIN;
```

```sql
INSERT INTO study_session (resource_id, studied_on, minutes)
VALUES (1, DATE '2026-04-03', 20);
```

```sql
UPDATE resource SET level = 3 WHERE id = 1;
```

```sql
SELECT level, (SELECT COUNT(*) FROM study_session WHERE resource_id = 1) AS sessions
FROM resource WHERE id = 1;
```

```sql
ROLLBACK;
```

```sql
SELECT level, (SELECT COUNT(*) FROM study_session WHERE resource_id = 1) AS sessions
FROM resource WHERE id = 1;
```

<details>
<summary>答え合わせ（二つの SELECT の予想を書いてから開く）</summary>

取り消し前は `3 | 3`、取り消し後は `2 | 2` です。同じ接続では、確定前の自分の変更も見えます。

Spring で二つの Repository を呼ぶ場合は、両方を呼ぶ Service メソッドをトランザクション境界にします。第2回の `UPDATE 0` は SQL のエラーにならないので、件数0を失敗とする仕様なら、アプリケーション側で検出します。

</details>

## 手を動かす B　二人で同じ行を更新する

ターミナルをもう一つ開き、同じフォルダで次を実行します。今の接続を A、新しい接続を B とします。

```sh
docker compose exec db psql -U learner -d study_lab
```

下の表を上から順に、指定した接続で実行してください。分離レベルは既定の `READ COMMITTED` です。各手順の「見ること」を、実行前に自分の言葉で書いてください。

| 順番 | 接続 | 入力 | 見ること |
|---:|---|---|---|
| 1 | A | `BEGIN;` のあと `UPDATE resource SET level = 3 WHERE id = 1;` | A は更新した行のロックを持ったままになる |
| 2 | B | `SELECT level FROM resource WHERE id = 1;` | 待つか。見えるレベルはいくつか |
| 3 | B | `BEGIN;` のあと `UPDATE resource SET level = 4 WHERE id = 1 AND level = 2;` | すぐ終わるか |
| 4 | A | `COMMIT;` | B の待ちはどうなるか |
| 5 | B | 手順3の結果を見てから `ROLLBACK;` | B の更新件数はいくつか |
| 6 | A | `UPDATE resource SET level = 2 WHERE id = 1;` | 次の回のために、確定済みの値を 2 に戻す |

手順3で B の入力が返ってこなくても、手順どおりです。A の `COMMIT` を先に実行します。

<details>
<summary>答え合わせ（A と B の結果を見てから開く）</summary>

手順2の B は待たず、確定済みの `2` が見えます。A がまだ確定していない `3` は見えません。

手順3の B は、同じ行を更新しようとして待ちます。手順4で A が `3` を確定すると、待ちが解けます。PostgreSQL は更新された行に対して `level = 2` を評価し直します。すでに 3 なので、B は書き換えません。手順5の結果は `UPDATE 0` です。`ROLLBACK` で B のトランザクションを終えます。

「画面で読んだ状態から変わっていたら更新しない」という API に使えます。変更を広く検知したいときは、更新のたびに増えるバージョン番号を、同じ形で `WHERE` に入れます。

手順6は自動で確定し、SQL基礎のレベルは 2 に戻ります。

</details>

## 持ち帰る

本を閉じて、次を言う。

> 複数の文を一緒に確定したり取り消したりする単位がトランザクション。`READ COMMITTED` では、他人の未確定の変更は見えず、ロックが解けたあと `WHERE` は評価し直される。

[第4回　制約](04-constraints.md) · [第6回　インデックス](06-indexes.md)
