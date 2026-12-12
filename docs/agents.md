# 開発中の会話から Knowledge Garden を使う

[教材一覧](../README.md) ・ [学習支援](../skills/study-companion/SKILL.md) ・ [教材作成](../skills/learning-materials/SKILL.md) ・ [教材の更新手順](../AGENTS.md)

使っているツールに **一度だけ** 登録します。教材と学習履歴は GitHub の `kushima-takeshi/knowledge-garden` に集約します。開発プロジェクトごとに設定ファイルを追加する必要はありません。

## 学習の伴走を頼む

最初に「今日は PostgreSQL の続きを勉強しよう。今回は記録なしで」と試します。[学習記録](../learning-log/README.md)の再開位置を開き、復習問題を挟まずに次の一歩を案内すれば成功です。自分の画面で教材と実行結果を見ながら進め、必要なときに「ヒントだけ」「ここは解説して」と頼めます。

通常は学習中の「今日はここまで」で、公開用の要約・再開位置を保存し、必要に応じて教材や指導方針を更新します。タブを閉じるだけでは実行されません。「記録なし」の指定は終了時にも有効です。学習外の「今日はここまで」や単なる教材の参照では保存しません。

**既に登録済みの場合**　プラグイン版はページ末尾の更新手順を使います。ファイルを直接登録した場合は、既存の教材作成スキルを残し、方法Bで学習支援だけを追加できます。以下の GitHub URL は main の内容を取得します。マージ前の試用には PR の作業ブランチを開き、同じブランチの `skills/study-companion/SKILL.md` を指定して「このブランチの手順で、記録なしで伴走して」と頼んでください。

## Antigravity で始める

### パソコンで使う場合

**方法A　ターミナルで `agy` が使える場合**　次の1行を実行します。実行するフォルダはどこでも構いません。

```sh
agy plugin install https://github.com/kushima-takeshi/knowledge-garden
```

`agy plugin list --json` で `knowledge-garden` が有効で、`skills` に `learning-materials` と `study-companion` があれば登録済みです。新しい会話を開いて下の動作確認を試します。

**方法B　アプリや IDE だけを使っている場合**　次の依頼を Antigravity に一度送ります。方法Aを済ませていれば不要です。

```text
Knowledge Garden の次の2つのスキルを Antigravity 全体に登録して。
https://raw.githubusercontent.com/kushima-takeshi/knowledge-garden/main/skills/learning-materials/SKILL.md
https://raw.githubusercontent.com/kushima-takeshi/knowledge-garden/main/skills/study-companion/SKILL.md
各ファイルの name が親フォルダ名と一致することを確認し、
ホームの .gemini/config/skills/<name>/SKILL.md にそれぞれ保存して。
同名の設定があれば上書きせず、既存の場所を教えて。開発中のプロジェクトは変更しないで。
```

新しい会話を開き、Customizations の Skills で `learning-materials` と `study-companion` が表示されることを確認します。手動で設定するときも、各スキルにつき上記のファイル1つで使えます。`~` は自分のホームフォルダです。Windows では通常 `%USERPROFILE%` です。

### Web や Remote Agents で使う場合

ローカルの設定はリモートには引き継がれません。リポジトリの [learning-materials](../skills/learning-materials) と [study-companion](../skills/study-companion) の各フォルダを手元に用意し、**Customizations → Skills → +（Add Skill）** からそのフォルダをアップロードします。リモート環境側でも GitHub にアクセスできるようにします。

[Google のスキル設定](https://antigravity.google/docs/skills/) ・ [プラグインの管理](https://antigravity.google/docs/plugins/) ・ [リモートの設定](https://antigravity.google/docs/remote-agents/#rules-and-skills)

## 最初に試すこと

別の開発プロジェクトで、新しい会話に次の文を送ります。

> Knowledge Garden で、未学習の教材が1回と表示される理由を扱った章を探して。リンクと理由だけ教えて。ファイルは変更しないで。

[PostgreSQL 第3回](../postgresql/catchup/lessons/03-left-join.md) と、`COUNT(*)` が結合後の行を数え、`COUNT(s.id)` は記録番号のある行を数えるという説明が返れば、教材を参照できています。開発元にも教材側にも変更は残りません。

## 普段の頼み方

| 頼み方 | 動作 |
|---|---|
| 「前にも似た話があった？ Knowledge Garden で探して」 | 関連する章と理由だけを返す |
| 「これ、教材にして」 | 直前の疑問をもとに、既存教材への追記か新規作成かを選ぶ |
| 「この例だと途中の行数が分からない。前の教材に追記して」 | 該当箇所を改善し、つまずいた理由と変更点を記録する |

会話をまたぐ場合は「Go のスライスで append 後の値が変わる条件を教材にして」のように題材を添えます。過去の会話全文は共有されません。

**公開範囲と権限**　教材もコミット履歴も公開です。案件名、実際のコード、ログ、個人情報は一般化します。スキルの登録だけで GitHub の権限は増えません。反映には、そのツールから使える GitHub 連携か、書き込み権限のある Git の認証が必要です。ローカルのコミットまでか、GitHub へ反映されたかは完了報告で確認できます。

## ツールを替えるとき

[教材作成](../skills/learning-materials/SKILL.md) と [学習支援](../skills/study-companion/SKILL.md) をそれぞれ、使うツールの個人用フォルダにコピーします。既存の同名ファイルを上書きしないでください。これまでの Codex 向けシンボリックリンクも引き続き使えます。

表は教材作成用のパスです。学習支援用には `learning-materials` の部分を `study-companion` に置き換えます。

| ツール | ファイルの保存先 |
|---|---|
| Antigravity（ファイルを直接置く場合） | `~/.gemini/config/skills/learning-materials/SKILL.md` |
| Codex | `~/.agents/skills/learning-materials/SKILL.md` |
| Claude Code | `~/.claude/skills/learning-materials/SKILL.md` |
| Cursor | `~/.cursor/skills/learning-materials/SKILL.md` |

スキルが使えない環境では、以下を共通指示やプロジェクト指示に入れます。共通指示がない場合は、会話の冒頭で一度伝えます。

```text
Knowledge Garden で学習の伴走を頼んだら skills/study-companion/SKILL.md を、
教材の作成・検索なら skills/learning-materials/SKILL.md を使い、
https://github.com/kushima-takeshi/knowledge-garden の AGENTS.md を読み、教材と学習履歴をこの公開リポジトリだけで管理してください。
参照依頼では変更しないでください。非公開の開発情報は持ち込まず、例を一般化してください。
```

## うまくいかないとき

- **スキルを使わない**　新しい会話で `study-companion` または `learning-materials` を名指しします。Antigravity では `/` から検索できます。プラグイン版は名前に `knowledge-garden:` が付くことがあります。
- **教材の場所に書けない**　GitHub 連携で教材リポジトリへのアクセスを確認します。ローカルのコピーを使う場合は開発元の外に置き、ツールにそのフォルダへのアクセスを許可します。プラグインのインストール先は教材を更新するための作業場所には使いません。
- **スキルを更新したい**　教材の追加・変更だけなら再登録は不要です。スキル本体を変更した場合、方法Aは `agy plugin uninstall knowledge-garden` のあと再インストールします。方法Bは自分の変更がないか確認してからファイルを差し替えます。
- **登録を解除したい**　方法Aは上のアンインストールだけを実行します。方法Bは追加したスキルのフォルダだけをスキル検索先の外へ移します。GitHub 上の教材は残ります。
