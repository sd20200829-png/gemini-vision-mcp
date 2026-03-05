# Vision MCP Server メモ

## 概要
Gemini 2.5 Flash で画像/動画を47カテゴリ一括分析する MCP サーバー。
Claude のトークンを消費せず構造化テキストを出力。
ComfyUI 対応のバイリンガル出力（ja + en + tags）。

## 実装状態 (2026-03-04)
- [x] categories.py — 47カテゴリ + BilingualField + Pydantic + 動的スキーマ
- [x] prompts.py — 全カテゴリプロンプト（バイリンガル指示付き） + compact変換
- [x] analyzer.py — Gemini API + 2層キャッシュ + リトライ + 拡張フォーマット対応
- [x] video_utils.py — OpenCV フレーム抽出
- [x] server.py — 5 MCP ツール + バイリンガル説明
- [x] .mcp.json — 登録設定（新パス反映済み）
- [x] CLAUDE.md — Vision MCP 使い方セクション + バイリンガル説明
- [x] .gitignore — git 登録準備済み
- [x] git init 済み
- [x] E2E テスト通過（バイリンガル出力確認済み）
- [ ] フォルダリネーム: 画像認識スキル → gemini-vision-mcp（手動・要セッション終了）
- [ ] .claude/settings.local.json のパス手動更新（リネーム後）
- [ ] ComfyUI カスタムノード化（将来）

## git 登録準備
- `git init` 済み（まだコミット未実施）
- コミット対象: vision_mcp/*.py, .mcp.json, .gitignore, .env.example, requirements.txt, CLAUDE.md, memory/index.md, memory/vision_mcp.md
- 除外: .env, .claude/, __pycache__, *_analysis.json, サンプル/, memo.txt, memory/{lessons,plan,preferences,renpy,security}.md

## フォルダリネーム手順（未実施）
1. Claude Code セッション終了
2. Windows Explorer で `N:\ComfyUI+AI\画像認識スキル` → `gemini-vision-mcp` にリネーム
3. `.claude/settings.local.json` の PYTHONPATH を `N:/ComfyUI+AI/gemini-vision-mcp` に更新
4. `.mcp.json` / `memory/vision_mcp.md` は更新済み

## バイリンガル出力 (BilingualField)
18カテゴリが `{ja, en, tags}` 形式で出力:
- `ja`: 日本語詳細分析
- `en`: 英語簡潔説明
- `tags`: ComfyUI/SD プロンプト用カンマ区切りタグ（underscore形式）

対象: style, body_language, relationship, background, composition, lighting,
color_palette, camera, mood, objects, spatial_depth, narrative, art_reference,
effects, lineart, texture, recommended_effects, recommended_composition

4つのリストカテゴリも各アイテムに `en` + `tags` フィールド付き:
characters, clothing, pose, expression

そのまま str のカテゴリ（25個）: reverse_prompt/negative_prompt/tags（元から英語）、
数値系、チェック系、会話生成、動画専用、その他

## 設計方針
- **全カテゴリ一括取得**: Gemini 無料枠の RPD(250回/日) が最もきつい制約
- **フィルタは返却時のみ**: categories パラメータは Claude への返却を絞るだけ
- **自動JSON保存**: `<画像名>_analysis.json` に全結果を常に保存
- **キャッシュ**: SHA-256(ファイル内容+extras) でL1メモリ+L2ファイル
- **compact時もtags保持**: compact_result はBilingualFieldのtagsを切り詰めない

## AI向けドキュメント階層
1. **CLAUDE.md** → いつ・なぜ使うか（セッション開始時に読まれる）
2. **MCP instructions** (server.py) → 何ができるか・推奨パターン（ツール一覧取得時）
3. **Tool docstring** → パラメータ詳細（ツール呼び出し時）

## MCP 登録
```json
{
  "mcpServers": {
    "vision-analyzer": {
      "command": "python",
      "args": ["-m", "vision_mcp"],
      "env": { "PYTHONPATH": "N:/ComfyUI+AI/gemini-vision-mcp" }
    }
  }
}
```

## 対応フォーマット
- 画像(11種): jpg, jpeg, jfif, jpe, png, webp, heic, heif, bmp, tiff, tif
- 動画(12種): mp4, m4v, avi, webm, mov, mkv, gif, mpeg, mpg, wmv, flv, 3gp
- `_MIME_OVERRIDES` で mimetypes 未対応の拡張子を補完（jfif, flv, wmv, 3gp）
- bmp/tiff/avi/mkv は Gemini 公式一覧外だがベストエフォートで対応

## Gemini API 注意点
- 無料枠: 10 RPM / 250 RPD / 250K TPM
- 公式画像MIME: jpeg, png, webp, heic, heif
- 公式動画MIME: mp4, mpeg, mov, webm, wmv, flv, 3gpp
- 動画: File API で直接アップロード (2GB まで)
- 構造化出力: response_schema に Pydantic モデルを渡す

## テスト結果
- 画像分析: 33秒 / 43キー出力 / JSON自動保存OK
- BilingualField: 12/12カテゴリ正常出力
- リスト en/tags: characters/clothing/pose/expression 全OK
- compact モード: tags保持確認済み
- キャッシュヒット: <1秒
- スキーマ変更後はキャッシュクリア必要（`~/.vision_mcp_cache/*.json`）
