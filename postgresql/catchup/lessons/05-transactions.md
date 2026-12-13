# 第5回　トランザクションで二つの変更をまとめる

**100円を移す途中で片方の処理だけ失敗したら、残高はどうなるでしょうか。** 口座1に500円、口座2に200円あります。口座1から100円を引き、口座2に100円を足します。移動の前後で合計700円を保つのが今回の条件です。

| 状態 | 口座1 | 口座2 | 合計 |
|---|---:|---:|---:|
| 開始時 | 500 | 200 | 700 |
| 引いただけ | 400 | 200 | 600 |
| 両方を変更 | 400 | 300 | 700 |

前半は一つの接続で、途中の状態を残さずにやり直す方法を試します。後半は二つの接続で、同じ行を更新するときの待ち方を観察します。前の回の表やデータは使いません。

## 前半　自分の変更を取り消す

### 1. 表を用意する

[練習用 DB に接続](../README.md#接続と再開)します。以前の版から続ける場合も、ここから始められます。`id` は口座番号、`balance` は円単位の残高です。1行が1口座です。前半の表はこの接続を閉じると消えます。

```sql
CREATE TEMP TABLE account (id integer PRIMARY KEY, balance integer NOT NULL);
INSERT INTO account VALUES (1, 500), (2, 200);
```

通常の psql では、1文ずつ実行すると成功した文はその都度確定します。1文目が確定してから2文目が失敗しても、1文目は取り消せません。そこで、複数の操作を一緒に確定・取り消しできる単位（トランザクション）を作ります。

### 2. まず引き出す

`BEGIN` でまとまりを開始します。`SET balance = balance - 100` は元の残高から100を引きます。`WHERE` で口座1だけを対象にします。

```sql
BEGIN;
UPDATE account SET balance = balance - 100 WHERE id = 1;
SELECT id, balance FROM account ORDER BY id;
```

自分の接続では変更が見えます。上の表のどの行でしょうか。今はまだ確定していません。

### 3. もう一方に足してから取り消す

```sql
UPDATE account SET balance = balance + 100 WHERE id = 2;
SELECT id, balance FROM account ORDER BY id;
```

2行の合計が700円に戻りました。ここで取り消すと、最後の足し算だけが戻るでしょうか。両方の残高を予想してから実行します。

```sql
ROLLBACK;
SELECT id, balance FROM account ORDER BY id;
```

<details>
<summary>実行結果と理由</summary>

`1 | 500` と `2 | 200` です。`ROLLBACK` は `BEGIN` 以降の変更をまとめて取り消します。表の作成と最初の2行は `BEGIN` より前なので残ります。

</details>

### 4. 自分で確定する

今度は同じ100円の移動をやり直し、最後に `COMMIT;` で確定します。二つの `UPDATE` がそれぞれ何行を処理したかも確認してください。

<details>
<summary>実行例と「更新0件」の注意点</summary>

```sql
BEGIN;
UPDATE account SET balance = balance - 100 WHERE id = 1;
UPDATE account SET balance = balance + 100 WHERE id = 2;
COMMIT;
SELECT id, balance FROM account ORDER BY id;
```

両方とも `UPDATE 1` で、結果は400円と300円です。確定後に `ROLLBACK` を実行しても、この移動は戻せません。一時テーブル自体は接続を閉じると消えます。

もし宛先を存在しない口座99にしたら、2文目は `UPDATE 0` で正常終了します。DB は「必ず1行」という意図を知りません。両方の件数が1であることを確かめ、違ったら確定前に取り消す必要があります。

</details>

## 後半　別の接続は何を見て、いつ待つ？

ここからは独立した実験です。残高500円の1行を、接続Aで400円に変更します。接続Bは「まだ500円なら300円にする」という条件で更新します。Aの変更は上書きされるでしょうか。

### 1. 二つの接続から見える表を作る

前半の接続を A として使えます。後半から始める場合は [練習用 DB に接続](../README.md#接続と再開)してください。通常の状態（`study_lab=#`）で始めます。

一時テーブルはほかの接続から見えないため、後半だけ練習用 DB に通常の表を作ります。**A で次のブロックを一度だけ実行**します。同名の表が既にある場合は先に進まず、自分の練習用か確認してください。

```sql
BEGIN;
CREATE TABLE public.pg_lab_balance (id integer PRIMARY KEY, balance integer NOT NULL);
INSERT INTO public.pg_lab_balance VALUES (1, 500);
COMMIT;
```

別のターミナルを開き、`postgresql/catchup` で次を実行します。これが B です。

```sh
docker compose exec db psql -U learner -d study_lab
```

以下は PostgreSQL の既定の分離レベル `READ COMMITTED` で試します。分離レベルは、ほかの接続の変更がいつ見えるかを決めます。

### 2. A で変更し、B で読む

**A** で更新し、確定せずに止めます。行のロックがかかり、同じ行への別の更新を待たせます。

```sql
BEGIN;
UPDATE public.pg_lab_balance SET balance = 400 WHERE id = 1;
```

**B** で読みます。待つか、どの金額が見えるかを確かめてください。

```sql
SELECT balance FROM public.pg_lab_balance WHERE id = 1;
```

### 3. B で同じ行を更新する

**B** で実行します。`AND balance = 500` は、読んだときの残高がまだ同じかを検査します。

```sql
BEGIN;
UPDATE public.pg_lab_balance SET balance = 300 WHERE id = 1 AND balance = 500;
```

B に入力欄が戻らなくても、そのまま **A** に切り替えます。B の更新件数を予想してから A で次を実行します。

```sql
COMMIT;
```

**B** に戻り、先ほどの `UPDATE` の件数を見てから次を実行します。

```sql
ROLLBACK;
SELECT balance FROM public.pg_lab_balance WHERE id = 1;
```

<details>
<summary>読み取りと更新の違い</summary>

B の通常の `SELECT` は待たずに確定済みの500を読みます。A の未確定の400は見えません。

B の `UPDATE` は待ちます。A が400を確定した時点で、B は更新後の行で条件を調べ直します。`balance = 500` が偽になるので `UPDATE 0` です。最後に見えるのは400です。

</details>

**考えてみる**　B の条件を `WHERE id = 1` だけにすると、待ちが終わった後の更新件数は変わりますか？

<details>
<summary>答えと理由</summary>

`UPDATE 1` です。口座番号は1のままなのでBは300に変更できます。その後Bが取り消すと400に戻ります。ロックだけでは古い値に基づく上書きは防げません。なお、残高の比較は途中で値が変わって500に戻った場合を検出できません。すべての変更を検知したい場合は更新ごとに増やす版番号を比較する方法があります。

</details>

### 4. 後片付け

途中で止めるときは A の未確定の処理を `ROLLBACK;` で終え、B の待ちが解けたら B も `ROLLBACK;` で終えます。両方の処理が終わったら B を `\q` で閉じ、**今回自分で作った練習用の表だけ**を A で削除します。後日やり直すときも、前の練習で残した表だと確認してから削除して手順1に戻ります。

```sql
DROP TABLE public.pg_lab_balance;
```

[第4回　制約](04-constraints.md) · [目次](../README.md) · [第6回　インデックス](06-indexes.md)
