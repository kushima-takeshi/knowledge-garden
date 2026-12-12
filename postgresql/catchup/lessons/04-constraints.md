# 第4回　入力チェックをすり抜けても、DBで守りたいこと

**25分**（予想 5分 → 実行 15分 → 説明 5分）  
**終了したら**: 失敗する挿入を見て、どの制約が止めたか言える。`CHECK` が `NULL` を止めない理由を言える。  
**前提**: [開始時のデータ](00-setup.md#start-data)。定義は [sql/init.sql](../sql/init.sql)。この回の挿入はすべて失敗するので、件数は変わりません。

## 見る

psql で `\d study_session` と `\d resource` を実行し、定義と次の表を対応させてください。

| 制約 | この教材で守るルール |
|---|---|
| PRIMARY KEY | 各行を、重複も NULL もない ID で特定できる |
| FOREIGN KEY（REFERENCES） | 学習記録が指す教材は実在する |
| NOT NULL | 日付や学習時間の欠落を防ぐ |
| CHECK | 学習時間は正の数、教材レベルは 1〜5 |
| UNIQUE | 同じ教材名の二重登録を防ぐ。この教材では教材名を一意にする |

## 手を動かす

次の3文は、それぞれどの制約で失敗するか、実行する前に書いてください。`BEGIN` は付けず、1文ずつ実行します。psql は文ごとに自動で確定します。失敗した文は行を追加しません。

```sql
INSERT INTO study_session (resource_id, studied_on, minutes)
VALUES (1, DATE '2026-04-03', 0);
```

```sql
INSERT INTO study_session (resource_id, studied_on, minutes)
VALUES (-1, DATE '2026-04-03', 25);
```

```sql
INSERT INTO resource (title) VALUES ('SQL基礎');
```

<details>
<summary>答え合わせ（3文の予想を書いてから開く）</summary>

1. `minutes` が 0 なので `CHECK` 違反です。
2. `resource_id = -1` の教材がないので、外部キー違反です。
3. 教材名 `SQL基礎` が既にあるので、一意制約違反です。

いずれも行は追加されません。アプリケーションの入力チェックは、利用者に理由を返すために役立ちます。データベースの制約は、バッチや別の API から書いても同じルールを守らせます。重複チェックの `SELECT` と `INSERT` の間に別の接続が登録しても、一意制約が重複を検出します。

</details>

### 読み返す

`CHECK (minutes > 0)` だけで、`minutes` の `NULL` を防げるでしょうか。予想してから、定義の `NOT NULL` の有無を見てください。

<details>
<summary>答え合わせ（予想を書いてから開く）</summary>

防げません。PostgreSQL の `CHECK` は、式が偽のときに拒否します。`NULL > 0` は真偽が決まらないため、`CHECK` は通ります。必須の列には `NOT NULL` も指定します。`minutes` は `NOT NULL` と `CHECK` の両方があるので、欠落と 0 以下の両方を止めます。

</details>

## 持ち帰る

本を閉じて、次を言う。

> 制約は、アプリケーション以外の経路からもルールを守らせる。`CHECK` は式が偽のときだけ拒否するので、`NULL` を止めるには `NOT NULL` が要る。

[第3回　結合と集計](03-left-join.md) · [第5回　トランザクション](05-transactions.md)
