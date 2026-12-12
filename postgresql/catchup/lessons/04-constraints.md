# 第4回　0分の記録はどこで止める？

**約25分** ・ [開始時のデータ](00-setup.md#start-data) ・ psql の通常の状態（`study_lab=#`）で実行

第3回では未学習の教材を「0回・0分」と表示しました。では、時間が0分の記録を1件入れておいたらどうなるでしょう。`COUNT(s.id)` がその番号を数えるので、今度は「1回・0分」になってしまいます。

このアプリでは実際に学習した時間を1分以上で記録します。画面で入力をチェックしても、ファイル取り込みや別の API から同じ表に書き込めます。そこで **どの経路で書いても守りたいルール** を DB の表に設定します。これが制約です。

## 1. どんな入力を受け付けるか調べる

次の2行を psql で1行ずつ実行します。`\d` は表の構造を表示する psql のコマンドです。末尾にセミコロンは付けません。

```text
\d study_session
\d resource
```

最初は `minutes` に注目します。列の横に `not null`、表の下のチェック制約に `minutes > 0` が見えます。なぜ2つ必要なのか、次の実験で確かめます。[表を作った SQL](../sql/init.sql) とも見比べてください。

| 制約 | この教材で守るルール |
|---|---|
| PRIMARY KEY | 各行を、重複も NULL もない ID で特定できる |
| FOREIGN KEY（REFERENCES） | 学習記録が指す教材は実在する |
| NOT NULL | 日付や学習時間の欠落を防ぐ |
| CHECK | 学習時間は正の数、教材レベルは 1〜5 |
| UNIQUE | 同じ教材名の二重登録を防ぐ。この教材では教材名を一意にする |

## 2. エラーから、破ったルールを特定する

**この3文はすべてエラーが出たら成功です。** エラーの英文が長くても、まず下の表にある語を探します。`BEGIN` は付けず、1文ずつ実行します。psql は文ごとに自動で確定します。失敗した文は行を追加しません。

**実験A**　実在する教材に、0分の記録を追加します。

```sql
INSERT INTO study_session (resource_id, studied_on, minutes)
VALUES (1, DATE '2026-04-03', 0);
```

**実験B**　今度は時間を25分にしますが、教材番号を存在しない `-1` にします。

```sql
INSERT INTO study_session (resource_id, studied_on, minutes)
VALUES (-1, DATE '2026-04-03', 25);
```

**実験C**　すでに登録済みの名前で、もう一つ教材を作ります。

```sql
INSERT INTO resource (title) VALUES ('SQL基礎');
```

| 実験 | 英語表示なら探す語 | 何を直せばよい？ |
|---|---|---|
| A | `check constraint` | `minutes` を1以上にする |
| B | `foreign key constraint` | 先に存在する教材番号を確認する |
| C | `unique constraint` | 登録済みの教材を使うか、別の名前を選ぶ |

いずれも行は追加されません。アプリケーションの入力チェックは、利用者に理由を返すために役立ちます。データベースの制約は、バッチや別の API から書いても同じルールを守らせます。重複チェックの `SELECT` と `INSERT` の間に別の接続が登録しても、一意制約が重複を検出します。

## 3. 0分と未入力を区別する

`0` は数値ですが、`NULL` は値がない状態です。まず判定結果だけを取り出します。

```sql
SELECT 0 > 0 AS zero_ok, (NULL::integer > 0) IS UNKNOWN AS missing_is_unknown;
```

`f | t` になります。1つ目は「0は0より大きい」が偽。2つ目は「未入力と0を比べた結果は不明か」が真です。`::integer` はここで扱う値が整数型であることを指定しています。

次も**エラーになることを確認する実験**です。エラー文のどこに `not-null` が出ているかを探してください。

```sql
INSERT INTO study_session (resource_id, studied_on, minutes)
VALUES (1, DATE '2026-04-03', NULL);
```

`CHECK (minutes > 0)` だけで、`minutes` の `NULL` を防げるでしょうか。予想してから、定義の `NOT NULL` の有無を見てください。

<details>
<summary>答え合わせ（予想を書いてから開く）</summary>

防げません。PostgreSQL の `CHECK` は、式が偽のときに拒否します。`NULL > 0` は真偽が決まらないため、`CHECK` は通ります。必須の列には `NOT NULL` も指定します。`minutes` は `NOT NULL` と `CHECK` の両方があるので、欠落と 0 以下の両方を止めます。

</details>

## 持ち帰る

**確認問題**　1回の記録を1〜1440分に限定するなら、`minutes` の定義をどうしますか。実際の表は変更せずに考えます。

<details>
<summary>定義の例</summary>

`minutes integer NOT NULL CHECK (minutes BETWEEN 1 AND 1440)`。両端は範囲に含まれ、未入力は `NOT NULL` が止めます。

</details>

次は、正しいデータだけを使っても、複数の書き込みの片方しか残らないと困る場合を扱います。

> 制約は、アプリケーション以外の経路からもルールを守らせる。`CHECK` は式が偽のときだけ拒否するので、`NULL` を止めるには `NOT NULL` が要る。

[第3回　結合と集計](03-left-join.md) · [第5回　トランザクション](05-transactions.md)
