"""Analysis category definitions and dynamic Pydantic schema generation."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, create_model


# ---------------------------------------------------------------------------
# Pydantic sub-models for structured category outputs
# ---------------------------------------------------------------------------

class BilingualField(BaseModel):
    """Trilingual output: Japanese description + English description + prompt tags."""
    ja: str = Field(description="Japanese description")
    en: str = Field(description="English description")
    tags: str = Field(default="", description="Comma-separated prompt tags for image generation")


class PersonFeatures(BaseModel):
    """Single person description."""
    index: int = Field(description="Person number (1-based)")
    face: str = Field(default="", description="Facial features (Japanese)")
    hair: str = Field(default="", description="Hair style and color (Japanese)")
    body_type: str = Field(default="", description="Body build (Japanese)")
    estimated_age: str = Field(default="", description="Estimated age range")
    en: str = Field(default="", description="English summary of this character")
    tags: str = Field(default="", description="Comma-separated prompt tags (e.g., 1girl, blue_eyes, long_hair)")


class ClothingItem(BaseModel):
    """Clothing description for one person."""
    person_index: int = Field(description="Person number (1-based)")
    description: str = Field(description="Clothing details (Japanese)")
    en: str = Field(default="", description="English clothing description")
    tags: str = Field(default="", description="Comma-separated prompt tags (e.g., school_uniform, white_shirt)")


class PoseInfo(BaseModel):
    """Pose description for one person."""
    person_index: int = Field(description="Person number (1-based)")
    pose: str = Field(description="Body pose and gesture description (Japanese)")
    en: str = Field(default="", description="English pose description")
    tags: str = Field(default="", description="Comma-separated prompt tags (e.g., standing, arms_crossed)")


class ExpressionInfo(BaseModel):
    """Expression/emotion for one person."""
    person_index: int = Field(description="Person number (1-based)")
    expression: str = Field(description="Facial expression (Japanese)")
    emotion: str = Field(description="Estimated emotion (Japanese)")
    en: str = Field(default="", description="English expression description")
    tags: str = Field(default="", description="Comma-separated prompt tags (e.g., smile, closed_eyes)")


class TimelineScene(BaseModel):
    """A single scene in a video timeline."""
    start_sec: float = Field(description="Start time in seconds")
    end_sec: float = Field(description="End time in seconds")
    description: str = Field(description="Scene description")


class DefectItem(BaseModel):
    """A single detected defect."""
    location: str = Field(description="Where in the image/frame")
    type: str = Field(description="Defect type (e.g., extra_fingers, face_distortion)")
    severity: str = Field(description="low / medium / high")
    detail: str = Field(default="", description="Additional detail")


class VideoDefectItem(BaseModel):
    """A video-specific defect."""
    timestamp_sec: float = Field(description="Timestamp in seconds")
    type: str = Field(description="Defect type (e.g., morphing, physics_violation)")
    severity: str = Field(description="low / medium / high")
    detail: str = Field(default="", description="Additional detail")


# ---------------------------------------------------------------------------
# Full analysis result model (all 23 categories as Optional fields)
# ---------------------------------------------------------------------------

class AnalysisResult(BaseModel):
    """Complete analysis result. Only requested categories are populated."""

    # --- Generation support ---
    reverse_prompt: Optional[str] = Field(
        None, description="SD/Flux recreation prompt (English)")
    style: Optional[BilingualField] = Field(
        None, description="Art style, color tone, technique analysis")
    negative_prompt: Optional[str] = Field(
        None, description="Negative prompt suggestions (English)")
    tags: Optional[str] = Field(
        None, description="Danbooru-style comma-separated tags (English)")

    # --- Subject analysis ---
    characters: Optional[list[PersonFeatures]] = Field(
        None, description="Person features with en/tags (multi-person)")
    clothing: Optional[list[ClothingItem]] = Field(
        None, description="Clothing details with en/tags per person")
    pose: Optional[list[PoseInfo]] = Field(
        None, description="Pose and gesture with en/tags per person")
    expression: Optional[list[ExpressionInfo]] = Field(
        None, description="Expression and emotion with en/tags per person")
    body_language: Optional[BilingualField] = Field(
        None, description="Body language deep psychological analysis")
    relationship: Optional[BilingualField] = Field(
        None, description="Relationship estimation between characters")

    # --- Scene analysis ---
    background: Optional[BilingualField] = Field(
        None, description="Background/environment description")
    composition: Optional[BilingualField] = Field(
        None, description="Composition analysis (rule of thirds, focal point, etc.)")
    lighting: Optional[BilingualField] = Field(
        None, description="Lighting analysis (direction, type, contrast)")
    color_palette: Optional[BilingualField] = Field(
        None, description="Dominant colors, harmony, temperature")
    camera: Optional[BilingualField] = Field(
        None, description="Camera angle, perspective, depth of field")
    mood: Optional[BilingualField] = Field(
        None, description="Overall mood, time of day, season")
    objects: Optional[BilingualField] = Field(
        None, description="Main objects list (props, furniture, vehicles, etc.)")
    spatial_depth: Optional[BilingualField] = Field(
        None, description="Spatial depth and layer structure (foreground/mid/back)")
    narrative: Optional[BilingualField] = Field(
        None, description="Story/situation interpretation")
    art_reference: Optional[BilingualField] = Field(
        None, description="Similar existing works/artists")

    # --- Technique analysis ---
    effects: Optional[BilingualField] = Field(
        None, description="Visual effects and post-processing used")
    lineart: Optional[BilingualField] = Field(
        None, description="Line art characteristics and technique")
    texture: Optional[BilingualField] = Field(
        None, description="Texture characteristics and technique")
    recommended_effects: Optional[BilingualField] = Field(
        None, description="Recommended effects and post-processing")
    recommended_composition: Optional[BilingualField] = Field(
        None, description="Recommended composition improvements")

    # --- Quality assurance ---
    defects: Optional[list[DefectItem]] = Field(
        None, description="Generation defects detected")
    ai_score: Optional[int] = Field(
        None, ge=1, le=10, description="AI-generation obviousness (1=natural, 10=obvious)")
    intent_check: Optional[str] = Field(
        None, description="Match assessment against original prompt")
    quality: Optional[str] = Field(
        None, description="Technical quality (resolution feel, noise, sharpness)")
    overall_quality: Optional[int] = Field(
        None, ge=1, le=10, description="Overall quality score (1=poor, 10=masterpiece)")
    character_quality: Optional[int] = Field(
        None, ge=1, le=10, description="Character rendering quality (1=poor, 10=perfect)")
    consistency: Optional[str] = Field(
        None, description="Internal consistency check (shadows, scale, perspective)")
    anatomical_check: Optional[str] = Field(
        None, description="Anatomical accuracy check (joints, proportions)")
    nsfw_rating: Optional[str] = Field(
        None, description="Content safety rating (SFW/Suggestive/NSFW)")
    watermark_detect: Optional[str] = Field(
        None, description="Watermark, logo, signature detection")

    # --- Dialogue generation ---
    dialogue_positive: Optional[str] = Field(
        None, description="Positive/cheerful dialogue for the scene")
    dialogue_negative: Optional[str] = Field(
        None, description="Negative/dark dialogue for the scene")
    dialogue_serious: Optional[str] = Field(
        None, description="Serious/dramatic dialogue for the scene")
    dialogue_joke: Optional[str] = Field(
        None, description="Humorous/comedy dialogue for the scene")
    dialogue_sexy: Optional[str] = Field(
        None, description="Flirty/sexy dialogue for the scene")
    dialogue_sexy_limit: Optional[str] = Field(
        None, description="Borderline sexy dialogue (within content limits)")

    # --- Video only ---
    timeline: Optional[list[TimelineScene]] = Field(
        None, description="Scene-by-scene timeline with timestamps")
    motion: Optional[str] = Field(
        None, description="Motion quality and frame coherence")
    video_defects: Optional[list[VideoDefectItem]] = Field(
        None, description="Video-specific defects (physics violations, morphing, etc.)")

    # --- Misc ---
    text_ocr: Optional[str] = Field(
        None, description="Text extracted from the image")
    summary: Optional[str] = Field(
        None, description="One-line summary (max 50 chars)")
    exif: Optional[str] = Field(
        None, description="EXIF/metadata and apparent generation parameters")

    # --- Custom ---
    custom: Optional[str] = Field(
        None, description="Custom analysis result (free-form)")


# ---------------------------------------------------------------------------
# Category registry: metadata for each category
# ---------------------------------------------------------------------------

CATEGORY_GROUPS = {
    "画像生成支援": ["reverse_prompt", "style", "negative_prompt", "tags"],
    "被写体分析": ["characters", "clothing", "pose", "expression", "body_language", "relationship"],
    "シーン分析": [
        "background", "composition", "lighting", "color_palette", "camera", "mood",
        "objects", "spatial_depth", "narrative", "art_reference",
    ],
    "技法分析": ["effects", "lineart", "texture", "recommended_effects", "recommended_composition"],
    "品質チェック": [
        "defects", "ai_score", "intent_check", "quality",
        "overall_quality", "character_quality", "consistency",
        "anatomical_check", "nsfw_rating", "watermark_detect",
    ],
    "会話生成": [
        "dialogue_positive", "dialogue_negative", "dialogue_serious",
        "dialogue_joke", "dialogue_sexy", "dialogue_sexy_limit",
    ],
    "動画専用": ["timeline", "motion", "video_defects"],
    "その他": ["text_ocr", "summary", "exif"],
}

CATEGORY_DESCRIPTIONS: dict[str, str] = {
    # 画像生成支援
    "reverse_prompt": "SD/Flux 用再現プロンプト生成",
    "style": "画風・色調・テクニック分析",
    "negative_prompt": "ネガティブプロンプト提案",
    "tags": "Danbooru 系タグ（カンマ区切り）",
    # 被写体分析
    "characters": "人物特徴（顔・髪・体型・年齢推定）複数対応",
    "clothing": "各人物の服装詳細",
    "pose": "ポーズ・ジェスチャー",
    "expression": "表情・感情",
    "body_language": "ボディランゲージ深層分析（心理的解釈）",
    "relationship": "人物間の関係性推定",
    # シーン分析
    "background": "背景・環境描写",
    "composition": "構図（三分割法・焦点・視線誘導）",
    "lighting": "ライティング（方向・種類・コントラスト）",
    "color_palette": "カラーパレット（支配色・調和・色温度）",
    "camera": "アングル・パース・被写界深度",
    "mood": "ムード・雰囲気・時間帯・季節感",
    "objects": "主要オブジェクト一覧（小道具・家具・乗り物等）",
    "spatial_depth": "空間の奥行き・レイヤー構造（前景・中景・後景）",
    "narrative": "物語・シチュエーション推定",
    "art_reference": "既存作品・作家の類似性",
    # 技法分析
    "effects": "使用されているエフェクト・仕上げ処理",
    "lineart": "線画の特徴・テクニック",
    "texture": "質感の特徴・テクニック",
    "recommended_effects": "推奨エフェクト・仕上げ処理",
    "recommended_composition": "推奨構図改善策",
    # 品質チェック
    "defects": "生成ミス検出（指・顔歪み・テキスト化け等）",
    "ai_score": "AI 生成バレ度（1-10 スケール）",
    "intent_check": "元プロンプトとの一致度チェック（要: original_prompt）",
    "quality": "技術品質（解像度感・ノイズ・鮮明度）",
    "overall_quality": "総合品質評価（1-10 スケール）",
    "character_quality": "キャラクター品質評価（1-10 スケール）",
    "consistency": "画面内整合性チェック（影の方向・スケール・パース矛盾）",
    "anatomical_check": "人体解剖学的正確性（関節角度・プロポーション）",
    "nsfw_rating": "コンテンツ安全性レーティング（SFW/Suggestive/NSFW）",
    "watermark_detect": "透かし・ロゴ・署名検出",
    # 会話生成
    "dialogue_positive": "シチュエーション会話（ポジティブ）",
    "dialogue_negative": "シチュエーション会話（ネガティブ）",
    "dialogue_serious": "シチュエーション会話（シリアス）",
    "dialogue_joke": "シチュエーション会話（ジョーク）",
    "dialogue_sexy": "シチュエーション会話（お色気）",
    "dialogue_sexy_limit": "シチュエーション会話（規制ギリギリお色気）",
    # 動画専用
    "timeline": "シーン時系列リスト（秒単位）",
    "motion": "モーション品質・フレーム間整合性",
    "video_defects": "動画破綻（物理法則違反・モーフィング等）",
    # その他
    "text_ocr": "画像内テキスト抽出",
    "summary": "一文要約（50 字以内）",
    "exif": "EXIF・メタデータ・生成パラメータ推定",
}

# Categories that output BilingualField (ja + en + tags)
BILINGUAL_CATEGORIES: set[str] = {
    "style", "body_language", "relationship",
    "background", "composition", "lighting", "color_palette", "camera", "mood",
    "objects", "spatial_depth", "narrative", "art_reference",
    "effects", "lineart", "texture", "recommended_effects", "recommended_composition",
}

# Categories with list items that include en + tags fields
BILINGUAL_LIST_CATEGORIES: set[str] = {
    "characters", "clothing", "pose", "expression",
}

ALL_CATEGORIES: list[str] = list(CATEGORY_DESCRIPTIONS.keys())

IMAGE_CATEGORIES: list[str] = [
    c for c in ALL_CATEGORIES if c not in ("timeline", "motion", "video_defects")
]

VIDEO_CATEGORIES: list[str] = list(ALL_CATEGORIES)


def validate_categories(categories: list[str]) -> list[str]:
    """Return valid categories, ignoring unknown ones."""
    return [c for c in categories if c in CATEGORY_DESCRIPTIONS]


def build_response_schema(categories: list[str]) -> type[BaseModel]:
    """Dynamically create a Pydantic model with only the requested fields.

    This is used to generate the JSON schema passed to Gemini's
    ``response_json_schema`` parameter so it returns only what we need.
    """
    field_definitions: dict = {}
    for cat in categories:
        field_info = AnalysisResult.model_fields.get(cat)
        if field_info is None:
            continue
        field_definitions[cat] = (field_info.annotation, field_info)

    # Always include custom if custom_instructions were provided
    if "custom" in categories:
        fi = AnalysisResult.model_fields["custom"]
        field_definitions["custom"] = (fi.annotation, fi)

    if not field_definitions:
        # Fallback: just summary
        fi = AnalysisResult.model_fields["summary"]
        field_definitions["summary"] = (fi.annotation, fi)

    return create_model("DynamicAnalysis", **field_definitions)


def get_category_registry() -> dict:
    """Return the full category registry for the list_categories tool."""
    result = {}
    for group_name, cat_ids in CATEGORY_GROUPS.items():
        result[group_name] = {
            cid: CATEGORY_DESCRIPTIONS[cid] for cid in cat_ids
        }
    return result
