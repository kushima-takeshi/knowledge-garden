# 開発中の会話から Knowledge Garden を使う

[教材一覧](../README.md) ・ [共通スキル](../skills/learning-materials/SKILL.md) ・ [教材の更新手順](../AGENTS.md)

使っているツールに **一度だけ** 登録します。教材と学習履歴は GitHub の `kushima-takeshi/knowledge-garden` に集約します。開発プロジェクトごとに設定ファイルを追加する必要はありません。

## Antigravity で始める

### パソコンで使う場合

**方法A　ターミナルで `agy` が使える場合**　次の1行を実行します。実行するフォルダはどこでも構いません。

```sh
agy plugin install https://github.com/kushima-takeshi/knowledge-garden
```

`agy plugin list --json` で `knowledge-garden` が有効で、`skills` に `learning-materials` があれば登録済みです。新しい会話を開いて下の動作確認を試します。

**方法B　アプリや IDE だけを使っている場合**　次の依頼を Antigravity に一度送ります。方法Aを済ませていれば不要です。

```text
Knowledge Garden の教材作成スキルをこの端末の Antigravity 全体に登録して。
https://raw.githubusercontent.com/kushima-takeshi/knowledge-garden/main/skills/learning-materials/SKILL.md
を読み、name が learning-materials であることを確認してから、ホームの
.gemini/config/skills/learning-materials/SKILL.md にそのまま保存して。
同名の設定があれば上書きせず、既存の場所を教えて。開発中のプロジェクトは変更しないで。
```

新しい会話を開き、Customizations の Skills で `learning-materials` が表示されることを確認します。手動で設定するときも、上記のファイル1つで使えます。`~` は自分のホームフォルダです。Windows では通常 `%USERPROFILE%` です。

### Web や Remote Agents で使う場合

ローカルの設定はリモートには引き継がれません。リポジトリの [learning-materials フォルダ](../skills/learning-materials)を手元に用意し、**Customizations → Skills → +（Add Skill）** からそのフォルダをアップロードします。リモート環境側でも GitHub にアクセスできるようにします。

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

同じ [SKILL.md](../skills/learning-materials/SKILL.md) を、使うツールの個人用フォルダにコピーします。既存の同名ファイルを上書きしないでください。これまでの Codex 向けシンボリックリンクも引き続き使えます。

| ツール | ファイルの保存先 |
|---|---|
| Antigravity（ファイルを直接置く場合） | `~/.gemini/config/skills/learning-materials/SKILL.md` |
| Codex | `~/.agents/skills/learning-materials/SKILL.md` |
| Claude Code | `~/.claude/skills/learning-materials/SKILL.md` |
| Cursor | `~/.cursor/skills/learning-materials/SKILL.md` |

スキルが使えない環境では、以下を共通指示やプロジェクト指示に入れます。共通指示がない場合は、会話の冒頭で一度伝えます。

```text
「これ、教材にして」「教材に追記して」「Knowledge Garden で探して」と頼んだときは、
https://github.com/kushima-takeshi/knowledge-garden の skills/learning-materials/SKILL.md
と AGENTS.md を読み、教材と学習履歴をこの公開リポジトリだけで管理してください。
参照依頼では変更しないでください。非公開の開発情報は持ち込まず、例を一般化してください。
```

## うまくいかないとき

- **スキルを使わない**　新しい会話で `learning-materials` を名指しします。Antigravity では `/` から検索できます。プラグイン版は名前に `knowledge-garden:` が付くことがあります。
- **教材の場所に書けない**　GitHub 連携で教材リポジトリへのアクセスを確認します。ローカルのコピーを使う場合は開発元の外に置き、ツールにそのフォルダへのアクセスを許可します。プラグインのインストール先は教材を更新するための作業場所には使いません。
- **スキルを更新したい**　教材の追加・変更だけなら再登録は不要です。スキル本体を変更した場合、方法Aは `agy plugin uninstall knowledge-garden` のあと再インストールします。方法Bは自分の変更がないか確認してからファイルを差し替えます。
- **登録を解除したい**　方法Aは上のアンインストールだけを実行します。方法Bは追加したスキルのフォルダだけをスキル検索先の外へ移します。GitHub 上の教材は残ります。
