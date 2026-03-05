# CLAUDE.md

## Security
- `.claude/settings.json` と `CLAUDE.md` はコードと同等にレビュー必須 — Hook悪用RCEリスク（CVE-2025-59536）
- 不審なリポジトリをクローンする前に `.claude/` フォルダを目視確認
- `bypass` モード（全確認スキップ）は使用禁止
- `.env` / `.ssh/` / `.aws/` への Read は `~/.claude/settings.json` でdeny済み
- `curl`/`wget`/`dig`/`ping` は `~/.claude/settings.json` でdeny済み

### セキュリティ情報収集
セッション開始時に `memory/security.md` の `最終セキュリティ確認:` 日付を確認する。
3日以上経過している（または未記載）場合は、作業開始前に以下を提案する：
「⚠️ Claude Code / MCP を狙った最新の攻撃手口をWebで調査し、memory/security.md を更新しませんか？」

### MCP サーバー導入時のルール
- **自社実装 or 信頼できるベンダーのみ**使用。Anthropic は外部MCPサーバーを審査しない
- 追加前に必ずソースコードまたは公式ドキュメントで権限スコープを確認
- MCPサーバーの設定は `.claude/settings.json` の `mcpServers` に記載し、PRレビュー必須
- 不要になったサーバーは即座に削除（残存権限を最小化）
- `enableAllProjectMcpServers` は使用禁止（脆弱性の原因となった設定）

## Memory System
Two layers (no duplication):
- **Auto memory** (`~/.claude/`): personal lessons, preferences, patterns
- **Project `memory/`**: project work only — `plan.md`, `progress.md`, `[name].md`
- "save memory" → classify and write to appropriate layer

## Workflow
- Subagents: Opus for planning/architecture, Sonnet for implementation. One task per subagent.
- On user correction: save pattern to auto memory immediately.
- 60s max silence — show current phase. Display exact error messages.
- Report concisely after reading CLAUDE.md.

## Style
- Naming: snake_case. Japanese mixed → English primary.
- Output: Markdown, tables/lists preferred.

## OCR (ndlocr-lite)
- **Trigger**: 画像(jpg/jpeg/png/tiff/tif/jp2/bmp)読み取り依頼時に自動使用
- **Command**: `python "/m/Program Files/ndlocr-lite/src/ocr.py" --sourceimg "<path>" --output "<dir>"`
- **Options**: `--sourcedir <dir>` (一括), `--viz True` (可視化)
- **Output**: `.txt`(テキスト), `.json`(座標・信頼度), `.xml`(構造化)
- **Flow**: `mkdir -p` → OCR実行 → `.txt`をRead → ユーザーに提示

## Vision MCP (vision-analyzer)
画像・動画の分析には vision-analyzer MCP を使う。Claude が直接画像を見るよりトークンを大幅に節約できる。

### いつ使うか
- ユーザーが画像/動画の分析・説明・評価を求めたとき
- 画像生成結果の品質チェック・プロンプト逆生成が必要なとき
- バッチ処理で複数画像を一括分析するとき

### 使わないとき
- 画像内テキストの正確な読み取り → ndlocr-lite OCR を使う
- 単純なファイル存在確認やメタデータ取得

### 典型ワークフロー
1. `list_categories` でカテゴリ一覧を確認（初回のみ）
2. `analyze_image` / `analyze_video` を呼ぶ
   - `categories` で Claude に返すカテゴリを絞る（Gemini は常に全カテゴリ取得）
   - `compact=true` でトークンをさらに節約（詳細は自動保存 JSON を参照）
3. 結果の `_full_results` パスに全データの JSON が自動保存される

### バイリンガル出力 (ComfyUI 対応)
18カテゴリは `{ja, en, tags}` 形式で出力される（BilingualField）:
- `ja`: 日本語の詳細分析
- `en`: 英語の簡潔な説明
- `tags`: ComfyUI / Stable Diffusion プロンプトにそのまま使えるタグ（カンマ区切り）

4つのリストカテゴリ（characters, clothing, pose, expression）は各アイテムに `en` + `tags` フィールド付き。
`tags` フィールドを結合すれば画像再現プロンプトが組み立てられる。

### 対応フォーマット
- 画像(11種): jpg/jpeg/jfif/jpe/png/webp/heic/heif/bmp/tiff/tif
- 動画(12種): mp4/m4v/avi/webm/mov/mkv/gif/mpeg/mpg/wmv/flv/3gp

### 注意事項
- Gemini 無料枠: **250 回/日** が最もきつい制約。同じ画像の再分析はキャッシュで回避される
- 初回分析は約 30-40 秒かかる。キャッシュヒット時は < 1 秒
- `intent_check` を使う場合は `original_prompt` パラメータを渡す
- `custom_analyze` で定義済みカテゴリ外の自由分析も可能
- スキーマ変更後はキャッシュクリア必要（`~/.vision_mcp_cache/*.json` 削除）

## AI Workflow Constraints
- No AI for repetitive/deterministic tasks — use templates, caching, rule-based logic.
- AI only for high-value reasoning. Treat tokens as finite resource.

## Use codex cli
To save tokens, prefer Codex CLI for implementation-heavy work.

Claude handles requirement clarification, task breakdown, constraint definition, review, and final decisions.
Codex CLI handles code investigation, multi-file edits, refactoring, test execution, and iterative fixes.

Delegate to Codex CLI first for changes spanning three or more files, or for tasks that require validation commands.
When delegating, clearly state the objective, target files, constraints, and definition of done.

Keep small single-file changes and design-only discussions in Claude.