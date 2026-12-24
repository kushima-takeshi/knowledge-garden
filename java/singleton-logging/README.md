# ログでわかるシングルトンとミュータブルな状態

「シングルトンのクラスにミュータブルな変数を持たせていないか」。ログ処理のレビューでこう聞かれたら、どこを見ればよいでしょうか。

今回は、リクエストごとに `[A] start` のようなログを組み立てるクラスを読みます。A の処理中に B が始まっても、**A の終了ログには A の ID が付くこと**が要件です。ログの出力先やライブラリは省いて、文字列を作る部分だけを追います。

## 1. A の終了ログには何が出る？

[LogDemo.java](LogDemo.java) を開いてください。リクエストはここではアプリへの1件の処理依頼、ID はその依頼を区別する目印です。`a` と `b` はそれぞれの処理が使うログ整形用のオブジェクトを指します。

```java
LogFormatter a = LogFormatter.getInstance();
LogFormatter b = LogFormatter.getInstance();
System.out.println("same instance: " + (a == b));

a.setRequestId("A");
System.out.println(a.format("start"));

b.setRequestId("B");
System.out.println(b.format("start"));

System.out.println(a.format("end"));
```

`setRequestId` は ID を記録し、`format` はその ID と出来事を1行にまとめます。オブジェクト同士の `==` は、二つの変数が同じ実体を指すかを調べます。**最初と最後の行を予想してから**実行してみてください。

**実行方法**　JDK 17 または 21 を使います。外部ライブラリは不要です。リポジトリのルートから次を実行します。ファイルだけを保存した場合は、そのフォルダで2行目から実行できます。

```sh
cd java/singleton-logging
java -version
java LogDemo.java
```

`java -version` で Java の版を確認し、最後の行でソースファイルを直接実行します。ファイルが見つからなければ、今いるフォルダに `LogDemo.java` があるか確認してください。

<details>
<summary>出力を照合する</summary>

```text
same instance: true
[A] start
[B] start
[B] end
```

最後に呼んだのは `a.format("end")` です。それでも B の終了として記録されました。このログを読んだ人には、A が終わったことが分かりません。

</details>

## 2. なぜ別の変数なのに ID が混ざるのか

クラスから作った一つひとつの実体が **インスタンス** です。**シングルトン** は、ある範囲でインスタンスを一つに絞り、複数の呼び出し元が同じものを使う設計です。サンプルの後半に仕組みがあります。

```java
private static final LogFormatter INSTANCE = new LogFormatter();

private LogFormatter() {}

public static LogFormatter getInstance() {
    return INSTANCE;
}
```

1. `new LogFormatter()` で実体を作ります。`static` の付いた `INSTANCE` はクラス側の変数で、このクラスの初期化時に一度だけ代入されます。`final` なので後から別の実体に差し替えられません。
2. コンストラクタが `private` なので、外のクラスから直接 `new LogFormatter()` はできません。
3. 呼び出し元は `getInstance()` で毎回同じ実体を受け取ります。だから `a == b` は `true` です。

```text
処理 A の変数 a ──┐
                  ├──→ LogFormatter の実体は一つ
処理 B の変数 b ──┘       └─ requestId を保存する場所も一つ
```

`requestId` はメソッドの外で宣言された変数（フィールド）です。`static` が付いていなくても、実体が一つなら、その実体のフィールドも一つです。メソッドを抜けても値が残ります。

| 順番 | 呼び出し | 共有フィールドの値 | 出力 |
|---|---|---|---|
| 1 | `a.setRequestId("A")` | A | なし |
| 2 | `a.format("start")` | A | `[A] start` |
| 3 | `b.setRequestId("B")` | B に上書き | なし |
| 4 | `b.format("start")` | B | `[B] start` |
| 5 | `a.format("end")` | B のまま | `[B] end` |

**一か所だけ変えて確かめる**　手元のコピーで最後の `a.format("end")` の出力行を、`b.setRequestId("B")` の直前に移して再実行します。A の終了行はどう変わりますか？

<details>
<summary>結果と、実際のサーバーで起きること</summary>

今度は `[A] start`、`[A] end`、`[B] start` の順です。違いを生んだのは、A が ID を読む前に B が上書きしたかどうかです。確認後は元の順序に戻してください。

実際のサーバーでは、複数のスレッド（処理の実行経路）が同じインスタンスを使って並行に処理することがあります。ここでは起こり得る順序の一つを、1本のスレッドで毎回再現しました。並行実行で必ずこの順番になるわけではありません。

</details>

**Spring のコードを読むとき**　標準の singleton スコープでは、Spring が管理するオブジェクト（Bean）はコンテナごと、Bean 定義ごとに一つです。ここでのコンテナは Spring がオブジェクトを作って管理する仕組みです。自前の `getInstance()` がなくても、同じ Bean が複数の処理に渡されていれば同じ点を確認します。

## 3. ミュータブルとは？　`final` なら安心？

作ったあとで、**同じオブジェクトの中身を変更できる**ことをミュータブル（可変）、変更できないことをイミュータブル（不変）といいます。Java では次の二つを分けて見ます。

| フィールドの例 | 変数に別の値を再代入できる？ | 参照先の中身を変更できる？ |
|---|---|---|
| `private String requestId;` | できる | `String` 自体は不変 |
| `private final String prefix = "APP";` | できない | `String` 自体は不変 |
| `private final StringBuilder line = new StringBuilder();` | できない | `append` で変更できる |

最初の例では、文字列 `"A"` 自体は変わりません。`requestId` が指す先が `"B"` に切り替わり、**ログ整形用オブジェクトの状態**が変わりました。`INSTANCE` に `final` が付いていても、この変更はできます。

### レビュー練習

別の実装で、リクエスト ID を引数で渡すようにしました。次の断片はシングルトンの内部です。`StringBuilder` は `append` で末尾に文字を足し、`toString()` でその時点の文字列を返します。

```java
private final StringBuilder line = new StringBuilder();

public String format(String id) {
    return line.append("[").append(id).append("]").toString();
}
```

同じ実体で `format("A")`、`format("B")` と順番に呼びます。2回目は `[B]` だけを返したい場合、どこを指摘しますか？

<details>
<summary>ヒント</summary>

1回目の呼び出しが終わったとき、`line` はどこにあり、何が入っていますか？

</details>

<details>
<summary>答えと理由</summary>

2回目は `[A][B]` です。`final` が防ぐのは `line` への再代入です。1回目の `[A]` が入ったオブジェクトに2回目も追記しています。順番に呼ぶだけでも混ざります。

この長さなら `return "[" + id + "]";` で済みます。組み立てに `StringBuilder` が必要なら、メソッドの中で毎回 `new` し、その呼び出しだけで使います。共有フィールドの参照をローカル変数にコピーするだけでは同じ実体のままです。

</details>

## 4. ログの形式を保ったまま直す

[最初のファイル](LogDemo.java) のコピーで、① A 開始、② B 開始、③ A 終了の順序と、シングルトンを維持してください。出力したいのは次の4行です。

```text
same instance: true
[A] start
[B] start
[A] end
```

`format` がログを1行作るために必要な情報を考え、呼び出し側と受け取る側を書き換えて `java LogDemo.java` で確かめます。

<details>
<summary>ヒント</summary>

「今の ID を覚えておいて」「後で出力して」の二つを、1回の呼び出しにまとめられますか？

</details>

<details>
<summary>修正例と、修正後に試すこと</summary>

`LogFormatter` から `requestId` フィールドと `setRequestId` を削除し、既存の `format` を次に置き換えます。

```java
public String format(String requestId, String event) {
    return "[" + requestId + "] " + event;
}
```

`main` の最初の3行は残し、`a.setRequestId("A");` から最後の出力までを次に置き換えます。

```java
System.out.println(a.format("A", "start"));
System.out.println(b.format("B", "start"));
System.out.println(a.format("A", "end"));
```

ID は呼び出しごとの引数です。B の呼び出しには、A が後で読む ID を上書きする場所がありません。1行目が `true` のまま、最後が `[A] end` になることを確認します。さらに B の ID だけを `"C"` に変え、A の2行が変わらないかを試します。

元の二つのメソッドにそれぞれ `synchronized` を付けて、同時に一つずつしか実行できないようにしても、表の順番は起こり得ます。A の設定と出力の**間**に B が設定できるからです。

</details>

## 5. 実務のチェックに戻る

1. **誰が同じ実体を使うか。** インスタンスの取得元や Bean のスコープを確認します。`static` フィールドも別途確認します。
2. **どこで書き換えるか。** フィールドへの代入に加え、`final` の参照先への `append`、`add`、`put` も探します。呼び出し先での変更にも注意します。
3. **その値はいつまで必要か。** ログ1行分の ID や作業用バッファなら、引数やその場で作るローカル変数で済むかを見ます。全処理で共有する必要がある値なら、共有する理由と更新方法を別途確認します。

例えば `private static final Logger log` を見つけたら、ロガーの仕様で複数スレッドからの利用が想定されているか、呼び出し側がそのロガーにリクエストごとの値を設定していないかを確認します。`final` だけでは安全性を判断できません。

**レビューコメントの例**

> ログ整形クラスを複数のリクエストで共有しています。A の終了前に B が ID を設定すると、A のログに B の ID が出ます。ID を `format` の引数に移し、A 開始 → B 開始 → A 終了の順で最後の ID が A になることを確認しませんか。

[教材一覧に戻る](../../README.md)
