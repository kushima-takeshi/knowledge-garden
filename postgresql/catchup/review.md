# 応用問題と困ったときの調べ方

## 1日分の件数と合計を求める

**課題**　2026年4月2日の来場者数を会場ごとに求めてください。全会場について、会場名、開催回数、合計人数を返します。当日開催のない会場は両方0です。合計人数の多い順、同じなら会場番号の小さい順に並べます。

[新しい psql](README.md#接続と再開) で次を実行します。`hall` は1会場1行、`event` は1開催1行です。`hall_id` が会場の番号、`held_on` が開催日、`visitors` が各回の来場者数です。0人でも開催回数に含めます。

```sql
CREATE TEMP TABLE hall (id integer PRIMARY KEY, name text);
CREATE TEMP TABLE event (id integer PRIMARY KEY, hall_id integer, held_on date, visitors integer);
INSERT INTO hall VALUES (1, '東'), (2, '西'), (3, '南'), (4, '北');
INSERT INTO event VALUES
  (11, 1, DATE '2026-04-02', 15),
  (12, 1, DATE '2026-04-02', 10),
  (13, 2, DATE '2026-04-02', 0),
  (14, 3, DATE '2026-04-01', 20);
```

まず、西と南の開催回数にどんな差があるか考えます。

<details>
<summary>ヒント</summary>

会場の表を左にします。右の表からは会場番号と開催日の両方が一致する行を探します。開催の有無を判断できる列はどれでしょうか。

</details>

<details>
<summary>答えと、結果が違ったときの着眼点</summary>

```sql
SELECT h.name, COUNT(e.id) AS events, COALESCE(SUM(e.visitors), 0) AS total
FROM hall AS h
LEFT JOIN event AS e
  ON e.hall_id = h.id AND e.held_on = DATE '2026-04-02'
GROUP BY h.id, h.name
ORDER BY total DESC, h.id ASC;
```

| 会場 | 開催回数 | 合計人数 |
|---|---:|---:|
| 東 | 2 | 25 |
| 西 | 1 | 0 |
| 南 | 0 | 0 |
| 北 | 0 | 0 |

- 西には開催番号13があります。0人でも1回です。南は前日だけ、北は一度も開催されていません。
- 南と北が消えたら [日付条件の位置](lessons/07-month-summary.md) を確認します。
- 南や北も1回なら [何を数えているか](lessons/03-left-join.md#joined) を確認します。

</details>

## 本を閉じて答える3問

**1.** `LEFT JOIN` したのに、開催のない会場が1回になる。最初にどこを見ますか。

<details>
<summary>答え</summary>

`COUNT` の引数を見ます。`COUNT(*)` は、記録がなくても残った左の行を数えます。0回にするには、右表の NULL ではない主キーを数えます。合計が空のときの `SUM` は `NULL` なので、合計を0にするには `COALESCE` が要ります。

</details>

**2.** 更新の SQL で例外が起きなかった。必ず1行変わったでしょうか。

<details>
<summary>答え</summary>

更新0件も正常終了します。更新件数だけでは、対象が消えたのか、同時更新で条件を外れたのかを区別できません。理由を分けたいときは、必要に応じて対象の存在や現在の状態も確認します。

</details>

**3.** 会場番号で絞り、開催日と開催番号の降順で直近5件を取得する処理を速くしたい。複合インデックスの先頭列は何ですか。

<details>
<summary>答え</summary>

会場番号です。例えば `(hall_id, held_on DESC, id DESC)` の順です。等価条件、並び順、件数制限を、一つの索引でまとめて扱えるかを考えます。

</details>

## 回ごとの確認

気になる問いを選び、答えを開く前に理由を一つ説明してみてください。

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

**第3回.** 開催のない会場を残し、回数0・合計0人にするには、結合と集計をどう書きますか。

<details>
<summary>答え</summary>

`LEFT JOIN` で残し、`COUNT(右の主キー)` で回数を出し、`COALESCE(SUM(...), 0)` で合計を出します。組の合計で絞るのは `HAVING` です。

</details>

**第4回.** 0人を許す `CHECK (visitors >= 0)` は、`NULL` を拒否しますか。

<details>
<summary>答え</summary>

拒否しません。`CHECK` は式が偽のときだけ拒否し、`NULL` との比較は真偽が決まりません。必須にするには `NOT NULL` も指定します。

</details>

**第5回.** 既定の `READ COMMITTED` で、別の接続がまだ `COMMIT` していない更新は見えますか。待たされていた更新は、ロックが解けたあと何をしますか。

<details>
<summary>答え</summary>

`READ COMMITTED` では、他人の未確定の変更は見えません。ロックが解けたあと、`WHERE` は更新後の行に対して評価し直されます。条件を満たさなければ `UPDATE 0` です。

</details>

**第6回.** `LIMIT 5` を書くと、DB が調べる行も必ず5件になるでしょうか。

<details>
<summary>答え</summary>

画面に返すのは最大5件です。並び順に合う索引がなければ、全行を調べてから上位5件を決めることもあります。[実行計画](lessons/06-indexes.md)の `Seq Scan` と `Rows Removed by Filter` で確認できます。

</details>

**第7回.** 3月にだけ開催した会場が4月の集計から消えた。`LEFT JOIN` のあとに日付で絞った場合、何を見直しますか。

<details>
<summary>答え</summary>

期間外の開催しかない会場を残すには、日付条件を `LEFT JOIN` の `ON` に置きます。期間は開始日以上、翌月の初日未満です。

</details>

## 手元で詰まったとき

| 表示・症状 | 確認すること |
|---|---|
| `relation ... does not exist` | 接続を替えると一時テーブルは消える。同じ接続でその回の冒頭から表を作る。 |
| `relation ... already exists` | 一時テーブルなら新しい接続で最初からやり直す。通常の表を使う第5回後半は作成者と用途を確認する。 |
| `current transaction is aborted` | トランザクション内で前の SQL が失敗している。最初のエラーを読み、`ROLLBACK;` してからやり直す。 |
| 同時更新の演習で入力が返ってこない | [第5回](lessons/05-transactions.md) 後半の B の更新は A の確定を待つ。A で `COMMIT;` する。 |
| 実行計画が別画面に開く | `q` で psql に戻る。接続は閉じずに続ける。 |

起動と切断は [準備](lessons/00-setup.md) に戻ります。プロンプトが `study_lab-#` のときは SQL の続きを待っています。Ctrl+C で取り消します。

## 公式資料で読み進める

- テーブル作成、検索、結合、集計を通して復習する。[PostgreSQL 16 Tutorial](https://www.postgresql.org/docs/16/tutorial.html)
- NULL と CHECK、一意制約、外部キーの挙動を詳しく読む。[Constraints](https://www.postgresql.org/docs/16/ddl-constraints.html)
- COUNT と SUM の戻り値と、入力が空のときの扱いを確認する。[Aggregate Functions](https://www.postgresql.org/docs/16/functions-aggregate.html)
- READ COMMITTED で、別の更新を待ったあとの再評価を読む。[Transaction Isolation](https://www.postgresql.org/docs/16/transaction-iso.html)
- スキャン、コスト、実測行数の見方を練習する。[Using EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html)
- コンテナの環境変数とデータ保存先を確認する。[Docker Official Image / postgres](https://hub.docker.com/_/postgres)

[進捗へ戻る](README.md)
