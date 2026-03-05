"""Vision MCP Server — Gemini-powered image/video analysis.

Run directly: python -m vision_mcp.server
Or as MCP: claude mcp add vision-analyzer -- python path/to/server.py
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from .analyzer import AnalyzerError, GeminiAnalyzer
from .categories import (
    ALL_CATEGORIES,
    IMAGE_CATEGORIES,
    VIDEO_CATEGORIES,
    get_category_registry,
    validate_categories,
)
from .prompts import compact_result

# All logging to stderr (stdout is MCP JSON-RPC transport)
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("vision_mcp")

# Load .env from the project root (parent of vision_mcp/)
_project_root = Path(__file__).resolve().parent.parent
load_dotenv(_project_root / ".env")

# FastMCP server instance
mcp = FastMCP(
    "vision-analyzer",
    instructions=(
        "画像・動画を Gemini API で全47カテゴリ一括分析する MCP サーバー。\n"
        "\n"
        "■ 設計思想\n"
        "- Gemini は常に全カテゴリを1回の API コールで取得（RPD 250回/日を節約）\n"
        "- 全結果は <ファイル名>_analysis.json に自動保存される\n"
        "- categories パラメータは Claude への返却フィルタのみ（Gemini 側は変わらない）\n"
        "- compact=true で長文を切り詰め、Claude のトークンをさらに節約\n"
        "\n"
        "■ ツール選択ガイド\n"
        "- analyze_image: 画像1枚の分析（最も基本的な操作）\n"
        "- analyze_video: 動画分析（Gemini File API で直接アップロード）\n"
        "- batch_analyze: ディレクトリ内の画像を一括分析\n"
        "- custom_analyze: 定義済みカテゴリ外の自由記述分析\n"
        "- list_categories: 47カテゴリの一覧と説明を取得\n"
        "\n"
        "■ 推奨パターン\n"
        "- 概要だけ欲しい → categories=['summary'], compact=true\n"
        "- 品質チェック → categories=['defects','ai_score','quality','overall_quality']\n"
        "- プロンプト逆生成 → categories=['reverse_prompt','tags','style']\n"
        "- ComfyUIタグ収集 → categories=['style','characters','clothing','background','mood']\n"
        "  → 各カテゴリの .tags フィールドを結合してプロンプトに使用\n"
        "- 全部見たい → categories=None（デフォルト）\n"
        "- 詳細は JSON → _full_results パスのファイルを Read で参照\n"
        "\n"
        "■ バイリンガル出力 (ComfyUI対応)\n"
        "- 18カテゴリは {ja, en, tags} 形式で出力（BilingualField）\n"
        "- 4リストカテゴリ(characters/clothing/pose/expression)は各アイテムに en+tags 付き\n"
        "- tags: カンマ区切り英語タグ、ComfyUI/SD プロンプトにそのまま使用可能\n"
        "- compact モードでも tags は切り詰めずに保持される\n"
        "\n"
        "■ 制約\n"
        "- 初回分析: 約30-40秒 / キャッシュヒット: <1秒\n"
        "- Gemini無料枠: 10 RPM, 250 RPD, 250K TPM\n"
        "- 同一ファイルは SHA-256 ハッシュでキャッシュされ再分析を回避\n"
    ),
)

# Lazy-initialized analyzer
_analyzer: GeminiAnalyzer | None = None


def _get_analyzer() -> GeminiAnalyzer:
    global _analyzer
    if _analyzer is not None:
        return _analyzer

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise AnalyzerError(
            "no_api_key",
            "GEMINI_API_KEY environment variable not set. "
            "Get a free key at https://aistudio.google.com/",
        )

    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    cache_dir_str = os.environ.get("VISION_MCP_CACHE_DIR")
    cache_dir = Path(cache_dir_str) if cache_dir_str else None

    _analyzer = GeminiAnalyzer(
        api_key=api_key,
        model=model,
        cache_dir=cache_dir,
    )
    logger.info("GeminiAnalyzer initialized (model=%s)", model)
    return _analyzer


def _save_result(result: dict, save_path: str) -> None:
    """Save full result to a JSON file."""
    p = Path(save_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Results saved to %s", save_path)


def _auto_save_path(file_path: str) -> str:
    """Generate automatic save path: <file>_analysis.json next to the original."""
    p = Path(file_path)
    return str(p.parent / f"{p.stem}_analysis.json")


def _filter_categories(full_result: dict, categories: list[str] | None) -> dict:
    """Filter full analysis result to only requested categories.

    If categories is None or empty, return all results.
    """
    if not categories:
        return full_result
    valid = validate_categories(categories)
    if not valid:
        return full_result
    return {k: v for k, v in full_result.items() if k in valid}


# ------------------------------------------------------------------
# MCP Tools
# ------------------------------------------------------------------


@mcp.tool()
def analyze_image(
    image_path: str,
    categories: list[str] | None = None,
    original_prompt: str = "",
    custom_instructions: str = "",
    compact: bool = False,
    save_path: str = "",
) -> str:
    """Analyze an image using Gemini vision API.

    Gemini always analyzes ALL categories in one call (maximizing value
    per API request). The 'categories' parameter filters what is returned
    to Claude. Full results are always saved to JSON.

    Args:
        image_path: Absolute path to image file (jpg/png/webp/heic/bmp/tiff).
        categories: Filter which categories to return to Claude.
                    None = return all. Use list_categories for options.
        original_prompt: Original generation prompt (enables intent_check).
        custom_instructions: Additional free-form analysis instructions.
        compact: If true, truncate returned results to save Claude tokens.
        save_path: Path to save full JSON. Defaults to <image>_analysis.json.

    Returns:
        JSON with analysis results (filtered by categories if specified).
    """
    try:
        analyzer = _get_analyzer()

        # Always analyze ALL categories via Gemini
        full_result = analyzer.analyze_image(
            image_path=image_path,
            original_prompt=original_prompt or None,
            custom_instructions=custom_instructions or None,
        )

        # Always save full results to JSON
        actual_save = save_path or _auto_save_path(image_path)
        _save_result(full_result, actual_save)

        # Filter for Claude response
        filtered = _filter_categories(full_result, categories)

        if compact:
            filtered = compact_result(filtered)

        filtered["_full_results"] = actual_save
        return json.dumps(filtered, ensure_ascii=False, indent=2)

    except AnalyzerError as e:
        return json.dumps(e.to_dict(), ensure_ascii=False)
    except Exception as e:
        logger.exception("Unexpected error in analyze_image")
        return json.dumps({"error": "unexpected", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def analyze_video(
    video_path: str,
    categories: list[str] | None = None,
    frame_interval: int = 5,
    custom_instructions: str = "",
    compact: bool = False,
    save_path: str = "",
) -> str:
    """Analyze a video using Gemini vision API.

    Gemini always analyzes ALL categories in one call.
    The 'categories' parameter filters what is returned to Claude.

    Args:
        video_path: Absolute path to video file (mp4/avi/webm/mov/mkv/gif).
        categories: Filter which categories to return. None = return all.
        frame_interval: Reserved for future frame-based analysis.
        custom_instructions: Additional free-form analysis instructions.
        compact: If true, truncate returned results to save Claude tokens.
        save_path: Path to save full JSON. Defaults to <video>_analysis.json.

    Returns:
        JSON with analysis results (filtered by categories if specified).
    """
    try:
        analyzer = _get_analyzer()

        full_result = analyzer.analyze_video(
            video_path=video_path,
            frame_interval=frame_interval,
            custom_instructions=custom_instructions or None,
        )

        actual_save = save_path or _auto_save_path(video_path)
        _save_result(full_result, actual_save)

        filtered = _filter_categories(full_result, categories)

        if compact:
            filtered = compact_result(filtered)

        filtered["_full_results"] = actual_save
        return json.dumps(filtered, ensure_ascii=False, indent=2)

    except AnalyzerError as e:
        return json.dumps(e.to_dict(), ensure_ascii=False)
    except Exception as e:
        logger.exception("Unexpected error in analyze_video")
        return json.dumps({"error": "unexpected", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def batch_analyze(
    directory: str,
    categories: list[str] | None = None,
    pattern: str = "*.jpg",
    compact: bool = True,
    save_path: str = "",
) -> str:
    """Batch analyze all images in a directory.

    Each image is fully analyzed (all categories). Results are saved
    per-file as JSON. The 'categories' parameter filters Claude output.

    Args:
        directory: Path to directory containing images.
        categories: Filter which categories to return. None = return all.
        pattern: Glob pattern for file matching (e.g., "*.jpg", "*.png").
        compact: If true, return abbreviated results (recommended for batch).
        save_path: Directory to save per-file JSONs. Defaults to next to each file.

    Returns:
        JSON object mapping filename to analysis results.
    """
    try:
        analyzer = _get_analyzer()

        dir_path = Path(directory)
        if not dir_path.is_dir():
            return json.dumps(
                {"error": "not_a_directory", "message": f"Not a directory: {directory}"},
                ensure_ascii=False,
            )

        files = sorted(dir_path.glob(pattern))
        if not files:
            return json.dumps(
                {"error": "no_files", "message": f"No files matching '{pattern}' in {directory}"},
                ensure_ascii=False,
            )

        save_dir = Path(save_path) if save_path else None
        if save_dir:
            save_dir.mkdir(parents=True, exist_ok=True)

        results: dict = {}
        for i, fpath in enumerate(files):
            logger.info("Batch [%d/%d]: %s", i + 1, len(files), fpath.name)
            try:
                full_result = analyzer.analyze_image(image_path=str(fpath))

                # Save full result
                if save_dir:
                    _save_result(full_result, str(save_dir / f"{fpath.stem}.json"))
                else:
                    _save_result(full_result, _auto_save_path(str(fpath)))

                # Filter for Claude
                filtered = _filter_categories(full_result, categories)
                if compact:
                    filtered = compact_result(filtered)
                results[fpath.name] = filtered

            except AnalyzerError as e:
                results[fpath.name] = e.to_dict()
            except Exception as e:
                results[fpath.name] = {"error": "unexpected", "message": str(e)}

        return json.dumps(results, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.exception("Unexpected error in batch_analyze")
        return json.dumps({"error": "unexpected", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def custom_analyze(
    file_path: str,
    instruction: str,
    compact: bool = False,
    save_path: str = "",
) -> str:
    """Run a fully custom analysis with free-form instructions.

    Use this when predefined categories don't cover your needs.

    Args:
        file_path: Absolute path to image or video file.
        instruction: Free-form analysis instruction in any language.
                     Example: "List all accessories worn by each person"
        compact: If true, truncate results to save tokens.
        save_path: Optional path to save full results.

    Returns:
        JSON with the custom analysis result.
    """
    try:
        analyzer = _get_analyzer()
        result = analyzer.custom_analyze(
            file_path=file_path,
            instruction=instruction,
        )

        if save_path:
            _save_result(result, save_path)

        if compact:
            result = compact_result(result)
            if save_path:
                result["_full_results"] = save_path

        return json.dumps(result, ensure_ascii=False, indent=2)

    except AnalyzerError as e:
        return json.dumps(e.to_dict(), ensure_ascii=False)
    except Exception as e:
        logger.exception("Unexpected error in custom_analyze")
        return json.dumps({"error": "unexpected", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def list_categories() -> str:
    """List all available analysis categories grouped by type.

    Returns:
        JSON with category groups, each containing category IDs and descriptions.
        Use these IDs in the 'categories' parameter of analyze_image/analyze_video.
    """
    registry = get_category_registry()
    registry["_info"] = {
        "total": len(ALL_CATEGORIES),
        "image_only": sorted(set(IMAGE_CATEGORIES) - set(VIDEO_CATEGORIES)),
        "video_only": sorted(set(VIDEO_CATEGORIES) - set(IMAGE_CATEGORIES)),
        "usage": (
            "Gemini always analyzes ALL categories in one call. "
            "Use 'categories' param to filter what is returned to Claude. "
            "Full results are always saved to JSON file."
        ),
    }
    return json.dumps(registry, ensure_ascii=False, indent=2)


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

def main():
    """Run the MCP server."""
    logger.info("Starting Vision MCP Server...")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
