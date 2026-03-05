"""Gemini API wrapper with caching and rate-limit handling."""

from __future__ import annotations

import hashlib
import json
import logging
import mimetypes
import os
import time
from pathlib import Path

from google import genai
from google.genai import types

from .categories import (
    IMAGE_CATEGORIES,
    VIDEO_CATEGORIES,
    build_response_schema,
    validate_categories,
)
from .prompts import (
    SYSTEM_INSTRUCTION,
    build_custom_prompt,
    build_prompt,
    compact_result,
)

logger = logging.getLogger(__name__)

# Supported file extensions
# Gemini API official: jpeg, png, webp, heic, heif (image) / mp4, mpeg, mov, webm, wmv, flv, 3gpp (video)
# bmp, tiff, avi, mkv, gif are kept for best-effort compatibility
IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".jfif", ".jpe",   # image/jpeg variants
    ".png",                               # image/png
    ".webp",                              # image/webp
    ".heic", ".heif",                     # image/heic, image/heif
    ".bmp",                               # image/bmp (best-effort)
    ".tiff", ".tif",                      # image/tiff (best-effort)
}
VIDEO_EXTENSIONS = {
    ".mp4", ".m4v",                       # video/mp4
    ".avi",                               # video/x-msvideo (best-effort)
    ".webm",                              # video/webm
    ".mov",                               # video/quicktime
    ".mkv",                               # video/x-matroska (best-effort)
    ".gif",                               # image/gif (animation)
    ".mpeg", ".mpg",                      # video/mpeg
    ".wmv",                               # video/wmv
    ".flv",                               # video/x-flv
    ".3gp",                               # video/3gpp
}

# Fallback MIME types for extensions that mimetypes module doesn't resolve correctly
_MIME_OVERRIDES: dict[str, str] = {
    ".jfif": "image/jpeg",
    ".flv": "video/x-flv",
    ".wmv": "video/wmv",
    ".3gp": "video/3gpp",
}

# Gemini File API upload threshold (20 MB)
INLINE_SIZE_LIMIT = 20 * 1024 * 1024

# Rate-limit defaults
DEFAULT_MAX_RETRIES = 3
DEFAULT_RETRY_BASE_DELAY = 2.0


class AnalyzerError(Exception):
    """Structured error returned to MCP client."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)

    def to_dict(self) -> dict:
        return {"error": self.code, "message": self.message}


class GeminiAnalyzer:
    """Wraps the Google Gemini API for image/video analysis.

    Features:
    - SHA-256 content-based caching (file-based, survives restarts)
    - Exponential backoff retry on rate-limit errors
    - Dynamic Pydantic schema generation for structured output
    - Compact mode for token-saving results
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.5-flash",
        cache_dir: Path | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
        retry_base_delay: float = DEFAULT_RETRY_BASE_DELAY,
    ):
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.cache_dir = cache_dir or Path.home() / ".vision_mcp_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_retries = max_retries
        self.retry_base_delay = retry_base_delay
        # In-memory L1 cache for batch operations within same session
        self._mem_cache: dict[str, dict] = {}

    # ------------------------------------------------------------------
    # Cache helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _content_hash(file_path: str, categories: list[str], extra: str = "") -> str:
        """SHA-256 of file content + sorted categories + extra key."""
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        h.update(",".join(sorted(categories)).encode())
        if extra:
            h.update(extra.encode())
        return h.hexdigest()

    def _cache_get(self, key: str) -> dict | None:
        # L1: memory
        if key in self._mem_cache:
            logger.debug("Cache hit (memory): %s", key[:12])
            return self._mem_cache[key]
        # L2: file
        cache_file = self.cache_dir / f"{key}.json"
        if cache_file.exists():
            try:
                data = json.loads(cache_file.read_text(encoding="utf-8"))
                self._mem_cache[key] = data
                logger.debug("Cache hit (file): %s", key[:12])
                return data
            except (json.JSONDecodeError, OSError):
                pass
        return None

    def _cache_set(self, key: str, result: dict) -> None:
        self._mem_cache[key] = result
        cache_file = self.cache_dir / f"{key}.json"
        try:
            cache_file.write_text(
                json.dumps(result, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as e:
            logger.warning("Failed to write cache: %s", e)

    # ------------------------------------------------------------------
    # Gemini API call with retry
    # ------------------------------------------------------------------

    @staticmethod
    def _guess_mime(file_path: str) -> str:
        ext = Path(file_path).suffix.lower()
        if ext in _MIME_OVERRIDES:
            return _MIME_OVERRIDES[ext]
        mime, _ = mimetypes.guess_type(file_path)
        return mime or "application/octet-stream"

    def _call_gemini(
        self,
        file_path: str,
        prompt_text: str,
        response_schema: type | None = None,
        is_video: bool = False,
    ) -> dict:
        """Send content to Gemini with retry on transient failures."""
        # Prepare content parts
        file_size = os.path.getsize(file_path)
        mime = self._guess_mime(file_path)

        if is_video or file_size >= INLINE_SIZE_LIMIT:
            # Use File API for videos and large files
            logger.info("Uploading via File API: %s (%.1f MB)", file_path, file_size / 1e6)
            uploaded = self.client.files.upload(file=file_path)
            # Wait for video processing if needed
            if is_video:
                while uploaded.state.name == "PROCESSING":
                    time.sleep(2)
                    uploaded = self.client.files.get(name=uploaded.name)
                if uploaded.state.name == "FAILED":
                    raise AnalyzerError("upload_failed", f"File processing failed: {file_path}")
            media_part = uploaded
        else:
            # Inline for small images
            with open(file_path, "rb") as f:
                image_bytes = f.read()
            media_part = types.Part.from_bytes(data=image_bytes, mime_type=mime)

        # Build config
        config: dict = {}
        if response_schema is not None:
            config["response_mime_type"] = "application/json"
            config["response_schema"] = response_schema

        # Retry loop
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=[media_part, prompt_text],
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        **config,
                    ),
                )
                # Parse JSON response
                text = response.text
                if not text:
                    raise AnalyzerError("empty_response", "Gemini returned empty response")
                return json.loads(text)

            except json.JSONDecodeError:
                # Gemini returned non-JSON; try to extract JSON
                logger.warning("Non-JSON response, attempting extraction")
                text = response.text
                start = text.find("{")
                end = text.rfind("}") + 1
                if start >= 0 and end > start:
                    return json.loads(text[start:end])
                raise AnalyzerError("parse_error", f"Cannot parse Gemini response: {text[:200]}")

            except AnalyzerError:
                raise

            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                if "429" in error_str or "rate" in error_str or "quota" in error_str:
                    delay = self.retry_base_delay * (2 ** attempt)
                    logger.warning("Rate limited, retry %d/%d in %.1fs", attempt + 1, self.max_retries, delay)
                    time.sleep(delay)
                elif "500" in error_str or "503" in error_str:
                    delay = self.retry_base_delay * (2 ** attempt)
                    logger.warning("Server error, retry %d/%d in %.1fs", attempt + 1, self.max_retries, delay)
                    time.sleep(delay)
                else:
                    raise AnalyzerError("gemini_error", f"Gemini API error: {e}")

        raise AnalyzerError("max_retries", f"Failed after {self.max_retries} retries: {last_error}")

    # ------------------------------------------------------------------
    # Public analysis methods
    # ------------------------------------------------------------------

    def analyze_image(
        self,
        image_path: str,
        original_prompt: str | None = None,
        custom_instructions: str | None = None,
    ) -> dict:
        """Analyze a single image with ALL categories at once.

        Always requests all image categories from Gemini (to maximize
        value per API call). intent_check is included only when
        original_prompt is provided.

        Args:
            image_path: Absolute path to the image file.
            original_prompt: Original generation prompt (for intent_check).
            custom_instructions: Additional free-form analysis instructions.

        Returns:
            Dict with analysis results for ALL image categories.
        """
        path = Path(image_path)
        if not path.exists():
            raise AnalyzerError("file_not_found", f"File not found: {image_path}")
        if path.suffix.lower() not in IMAGE_EXTENSIONS:
            raise AnalyzerError(
                "unsupported_format",
                f"Unsupported image format: {path.suffix}. Supported: {IMAGE_EXTENSIONS}",
            )

        # Always request all image categories
        all_cats = list(IMAGE_CATEGORIES)
        if not original_prompt and "intent_check" in all_cats:
            all_cats.remove("intent_check")
        if custom_instructions:
            all_cats.append("custom")

        # Cache key: file content + original_prompt + custom_instructions
        extra = (original_prompt or "") + (custom_instructions or "")
        cache_key = self._content_hash(image_path, all_cats, extra)
        cached = self._cache_get(cache_key)
        if cached:
            return cached

        # Build prompt and schema for ALL categories
        prompt_text = build_prompt(all_cats, original_prompt, custom_instructions)
        schema = build_response_schema(all_cats)

        # Call Gemini once with everything
        result = self._call_gemini(image_path, prompt_text, response_schema=schema)

        # Cache full result
        self._cache_set(cache_key, result)
        return result

    def analyze_video(
        self,
        video_path: str,
        frame_interval: int | None = None,
        custom_instructions: str | None = None,
    ) -> dict:
        """Analyze a video with ALL categories at once.

        Uses Gemini's native video understanding via File API.
        Always requests all video categories.

        Args:
            video_path: Absolute path to the video file.
            frame_interval: Not used for native upload (reserved for future).
            custom_instructions: Additional free-form analysis instructions.

        Returns:
            Dict with analysis results for ALL categories.
        """
        path = Path(video_path)
        if not path.exists():
            raise AnalyzerError("file_not_found", f"File not found: {video_path}")
        if path.suffix.lower() not in VIDEO_EXTENSIONS:
            raise AnalyzerError(
                "unsupported_format",
                f"Unsupported video format: {path.suffix}. Supported: {VIDEO_EXTENSIONS}",
            )

        # Always request all video categories (includes image + video-only)
        all_cats = list(VIDEO_CATEGORIES)
        if custom_instructions:
            all_cats.append("custom")

        extra = custom_instructions or ""
        cache_key = self._content_hash(video_path, all_cats, extra)
        cached = self._cache_get(cache_key)
        if cached:
            return cached

        prompt_text = build_prompt(all_cats, custom_instructions=custom_instructions)
        schema = build_response_schema(all_cats)

        result = self._call_gemini(video_path, prompt_text, response_schema=schema, is_video=True)

        self._cache_set(cache_key, result)
        return result

    def custom_analyze(
        self,
        file_path: str,
        instruction: str,
    ) -> dict:
        """Run a fully custom analysis with free-form instructions.

        Args:
            file_path: Path to the image or video file.
            instruction: Free-form analysis instruction.

        Returns:
            Dict with a "result" key containing the analysis.
        """
        path = Path(file_path)
        if not path.exists():
            raise AnalyzerError("file_not_found", f"File not found: {file_path}")

        is_video = path.suffix.lower() in VIDEO_EXTENSIONS
        prompt_text = build_custom_prompt(instruction)

        # No structured schema for custom — Gemini returns free-form JSON
        result = self._call_gemini(file_path, prompt_text, response_schema=None, is_video=is_video)

        return result
