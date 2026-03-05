# gemini-vision-mcp

Gemini API で画像・動画を **47カテゴリ一括分析**する Claude Code 用 MCP サーバー。

- 1回の API コールで全カテゴリ取得 → Gemini 無料枠（250 RPD）を節約
- **バイリンガル出力**: 18カテゴリが `{ja, en, tags}` 形式で出力
- **ComfyUI 対応**: `tags` フィールドをそのままプロンプトに貼り付け可能
- 全結果を `*_analysis.json` に自動保存 + SHA-256 キャッシュで再分析回避

## セットアップ

### 1. インストール

```bash
git clone https://github.com/<your-name>/gemini-vision-mcp.git
cd gemini-vision-mcp
pip install -e .
```

### 2. API キー設定

```bash
cp .env.example .env
```

`.env` を編集して Gemini API キーを設定:

```
GEMINI_API_KEY=your_api_key_here
```

> API キーは [Google AI Studio](https://aistudio.google.com/) で無料取得できます。

### 3. Claude Code に登録

リポジトリ内の `.mcp.json` が自動認識されます。Claude Code をリポジトリルートで開くだけで使えます。

他のプロジェクトから使う場合は `.mcp.json` をそのプロジェクトにコピー:

```json
{
  "mcpServers": {
    "vision-analyzer": {
      "command": "python",
      "args": ["-m", "vision_mcp"]
    }
  }
}
```

## 使い方

### 基本

```
# 画像を分析して
analyze_image("path/to/image.jpg")

# 概要だけ素早く
analyze_image("image.jpg", categories=["summary"], compact=True)

# ComfyUI プロンプト生成
analyze_image("image.jpg", categories=["reverse_prompt", "tags", "style"])
```

### 5つのツール

| ツール | 用途 |
|---|---|
| `analyze_image` | 画像1枚を分析 |
| `analyze_video` | 動画を分析（Gemini File API 経由） |
| `batch_analyze` | ディレクトリ内の画像を一括分析 |
| `custom_analyze` | 自由記述で独自分析 |
| `list_categories` | 47カテゴリの一覧を表示 |

### 推奨パターン

| 用途 | categories 指定 |
|---|---|
| 概要だけ | `["summary"]` |
| 品質チェック | `["defects", "ai_score", "quality", "overall_quality"]` |
| プロンプト逆生成 | `["reverse_prompt", "tags", "style"]` |
| ComfyUI タグ収集 | `["style", "characters", "clothing", "background", "mood"]` |
| 全結果 | 省略（デフォルト） |

## 47カテゴリ一覧

| グループ | カテゴリ |
|---|---|
| 画像生成支援 | `reverse_prompt` `style` `negative_prompt` `tags` |
| 被写体分析 | `characters` `clothing` `pose` `expression` `body_language` `relationship` |
| シーン分析 | `background` `composition` `lighting` `color_palette` `camera` `mood` `objects` `spatial_depth` `narrative` `art_reference` |
| 技法分析 | `effects` `lineart` `texture` `recommended_effects` `recommended_composition` |
| 品質チェック | `defects` `ai_score` `intent_check` `quality` `overall_quality` `character_quality` `consistency` `anatomical_check` `nsfw_rating` `watermark_detect` |
| 会話生成 | `dialogue_positive` `dialogue_negative` `dialogue_serious` `dialogue_joke` `dialogue_sexy` `dialogue_sexy_limit` |
| 動画専用 | `timeline` `motion` `video_defects` |
| その他 | `text_ocr` `summary` `exif` |

### バイリンガル出力 (BilingualField)

18カテゴリ (`style`, `background`, `composition`, `lighting`, `color_palette`, `camera`, `mood`, `objects`, `spatial_depth`, `narrative`, `art_reference`, `effects`, `lineart`, `texture`, `recommended_effects`, `recommended_composition`, `body_language`, `relationship`) は以下の形式で出力:

```json
{
  "ja": "日本語の詳細分析",
  "en": "English description",
  "tags": "1girl, blue_eyes, long_hair, school_uniform"
}
```

`characters` / `clothing` / `pose` / `expression` の各アイテムにも `en` + `tags` フィールドが付きます。

## 対応フォーマット

- **画像** (11種): jpg, jpeg, jfif, jpe, png, webp, heic, heif, bmp, tiff, tif
- **動画** (12種): mp4, m4v, avi, webm, mov, mkv, gif, mpeg, mpg, wmv, flv, 3gp

## 環境変数

| 変数 | 必須 | 説明 |
|---|---|---|
| `GEMINI_API_KEY` | ✓ | Gemini API キー |
| `GEMINI_MODEL` | — | 使用モデル（デフォルト: `gemini-2.5-flash`） |
| `VISION_MCP_CACHE_DIR` | — | キャッシュ保存先（デフォルト: `~/.vision_mcp_cache`） |

## 制約・注意事項

- **Gemini 無料枠**: 10 RPM / **250 RPD** / 250K TPM（RPD が最もきつい）
- **初回分析**: 約 30〜40 秒 / **キャッシュヒット**: 1 秒未満
- 同一ファイルは SHA-256 ハッシュでキャッシュされ、再分析を回避
- キャッシュクリアが必要な場合: `~/.vision_mcp_cache/*.json` を削除

## 依存関係

```
mcp[cli]>=1.0.0
google-genai>=1.0.0
pydantic>=2.0.0
opencv-python>=4.0.0
Pillow>=10.0.0
pyyaml>=6.0
python-dotenv>=1.0.0
```
