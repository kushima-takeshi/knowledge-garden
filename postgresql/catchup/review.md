# 復習

各回の「持ち帰る」を見ずに言えたら、その回は完了です。詰まったときの確認と、公式資料への入口もここにまとめます。

## 本を閉じて答える3問

**1.** `LEFT JOIN` したのに、0回にしたかった教材が1回になる。最初にどこを見ますか。

<details>
<summary>答え</summary>

`COUNT` の引数を見ます。`COUNT(*)` は、記録がなくても残った左の行を数えます。0回にするには、右表の NULL ではない主キーを数えます。合計が空のときの `SUM` は `NULL` なので、0分には `COALESCE` が要ります。

</details>

**2.** 更新の SQL で例外が起きなかった。必ず1行変わったでしょうか。

<details>
<summary>答え</summary>

更新0件も正常終了します。対象がなかったのか、同時に変更されて条件を外れたのかは、`WHERE` の条件と更新件数を見て区別します。

</details>

**3.** 特定の教材の最新5件を速くしたい。複合インデックスの先頭列は何ですか。

<details>
<summary>答え</summary>

教材 ID です。続けて、一覧の順に日付と ID を並べます。等価条件、並び順、件数制限を、一つの索引でまとめて扱えるかを考えます。

</details>

## 回ごとの確認

答えは各回の末尾と同じ内容です。ここだけで復習するときは、開く前に声に出してください。

**第1回.** 同点の行まで順番をテストで比較したい。`ORDER BY` に何を含めますか。

<details>
<summary>答え</summary>

一意に決まる列まで含めます。`OFFSET` は、ページを取る間に行が変わると境界がずれます。

</details>

**第2回.** 登録直後に、採番された ID をその文から受け取るには何を付けますか。存在しない ID の更新は、どう終わりますか。

<details>
<summary>答え</summary>

`RETURNING` を付けます。存在しない ID でもエラーにはならず、`UPDATE 0` です。シーケンスはロールバックしても戻りません。

</details>

**第3回.** 記録のない教材を残し、回数0・合計0分にするには、結合と集計をどう書きますか。

<details>
<summary>答え</summary>

`LEFT JOIN` で残し、`COUNT(右の主キー)` で回数を出し、`COALESCE(SUM(...), 0)` で合計を出します。組の合計で絞るのは `HAVING` です。

</details>

**第4回.** `CHECK (minutes > 0)` は、`NULL` を拒否しますか。

<details>
<summary>答え</summary>

拒否しません。`CHECK` は式が偽のときだけ拒否し、`NULL` との比較は真偽が決まりません。必須にするには `NOT NULL` も指定します。

</details>

**第5回.** 別の接続がまだ `COMMIT` していない更新は見えますか。待たされていた更新は、ロックが解けたあと何をしますか。

<details>
<summary>答え</summary>

`READ COMMITTED` では、他人の未確定の変更は見えません。ロックが解けたあと、`WHERE` は更新後の行に対して評価し直されます。条件を満たさなければ `UPDATE 0` です。

</details>

**仕上げ.** 3月の記録しかない教材が、4月の集計から消える。日付条件はどこにありますか。

<details>
<summary>答え</summary>

`WHERE` にあります。期間外だけの教材を残すには、日付条件を `LEFT JOIN` の `ON` に置きます。期間は開始日以上、翌月の初日未満です。

</details>

## 手元で詰まったとき

| 表示・症状 | 確認すること |
|---|---|
| `relation "resource" does not exist` | `SELECT current_database();` で接続先を確認する。`study_lab` なら [sql/init.sql](sql/init.sql) を実行する。 |
| `current transaction is aborted` | 開いたトランザクションの中で、前の SQL が失敗している。最初のエラーを読み、`ROLLBACK;` してから再実行する。 |
| 教材が4件、記録が5件ではない | [sql/init.sql](sql/init.sql) を再実行して開始状態に戻す。途中の演習で確定してしまった変更も、このスクリプトで消える。 |
| 同時更新の演習で入力が返ってこない | [第5回](lessons/05-transactions.md) の手順3を B で実行したなら、想定どおり待っている。A の画面で `COMMIT;` を実行する。 |
| 第6回で `session_bench` がない | 一時テーブルは、作った psql の画面でだけ見える。索引の前後の `EXPLAIN` は、同じ接続で実行する。 |

起動と切断は [準備](lessons/00-setup.md) に戻ります。プロンプトが `study_lab-#` のときは SQL の続きを待っています。Ctrl+C で取り消します。

## 公式資料で読み進める

- テーブル作成、検索、結合、集計を通して復習する。[PostgreSQL 16 Tutorial](https://www.postgresql.org/docs/16/tutorial.html)
- NULL と CHECK、一意制約、外部キーの挙動を詳しく読む。[Constraints](https://www.postgresql.org/docs/16/ddl-constraints.html)
- COUNT と SUM の戻り値と、入力が空のときの扱いを確認する。[Aggregate Functions](https://www.postgresql.org/docs/16/functions-aggregate.html)
- READ COMMITTED で、別の更新を待ったあとの再評価を読む。[Transaction Isolation](https://www.postgresql.org/docs/16/transaction-iso.html)
- スキャン、コスト、実測行数の見方を練習する。[Using EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html)
- コンテナの環境変数とデータ保存先を確認する。[Docker Official Image / postgres](https://hub.docker.com/_/postgres)

[進捗へ戻る](README.md)
