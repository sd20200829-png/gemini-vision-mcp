"""Gemini prompt templates and compact output transformation."""

from __future__ import annotations

SYSTEM_INSTRUCTION = (
    "You are a professional image/video analyst. "
    "Analyze the provided media with absolute precision. "
    "Do NOT hallucinate, fabricate, or speculate. "
    "If uncertain about any detail, state 'uncertain' explicitly. "
    "Output ONLY valid JSON matching the provided schema.\n\n"
    "OUTPUT LANGUAGE RULES:\n"
    "- Fields that are plain strings: output in Japanese unless noted otherwise.\n"
    "- reverse_prompt, negative_prompt, tags: always English.\n"
    "- Fields with {ja, en, tags} structure (BilingualField):\n"
    "  * 'ja': Japanese description (detailed, analytical)\n"
    "  * 'en': English description (concise, clear)\n"
    "  * 'tags': comma-separated English tags for Stable Diffusion / ComfyUI prompts. "
    "Use underscores for multi-word tags (e.g., long_hair, blue_sky). "
    "No spaces within tags. Order by visual importance.\n"
    "- List items with 'en' and 'tags' fields:\n"
    "  * 'en': English one-line summary of the item\n"
    "  * 'tags': comma-separated English prompt tags for that specific item\n"
)

# Per-category analysis instructions sent to Gemini
CATEGORY_INSTRUCTIONS: dict[str, str] = {
    # --- Generation support ---
    "reverse_prompt": (
        "Generate a Stable Diffusion / Flux compatible recreation prompt in English. "
        "Include subject description, style qualifiers, quality tags. "
        "Format: natural language prompt suitable for txt2img generation. "
        "Do NOT include negative prompt elements here."
    ),
    "style": (
        "Identify the art style (e.g., digital painting, anime, photorealistic, "
        "watercolor, oil painting, pixel art, 3D render). "
        "Describe color tone (warm/cool/neutral/muted/vibrant), "
        "rendering technique, and any notable artistic influences. "
        "Output as {ja, en, tags}. "
        "tags example: digital_painting, anime_style, warm_colors, soft_shading, cel_shading"
    ),
    "negative_prompt": (
        "Generate a negative prompt in English listing elements to avoid "
        "when recreating this image. Include quality issues to exclude "
        "(e.g., blurry, low quality, deformed) and unwanted elements."
    ),
    "tags": (
        "Generate Danbooru-style tags as a comma-separated English list. "
        "Include: character features, clothing, pose, expression, background, "
        "art style, quality tags. Order by importance. Minimum 15 tags."
    ),

    # --- Subject analysis ---
    "characters": (
        "List every person/character visible. For each, describe: "
        "facial features (eye color/shape, nose, mouth), "
        "hair (style, color, length), body type/build, "
        "and estimated age range. Use person_index starting from 1. "
        "If no persons are visible, return an empty list. "
        "For each person, also provide 'en' (English one-line summary) and "
        "'tags' (e.g., 1girl, blue_eyes, long_blonde_hair, slim, teenage)."
    ),
    "clothing": (
        "For each person/character, describe their clothing in detail: "
        "top, bottom, footwear, accessories, colors, patterns, materials. "
        "Match person_index to the characters list. "
        "For each, also provide 'en' (English summary) and "
        "'tags' (e.g., school_uniform, white_shirt, pleated_skirt, red_ribbon)."
    ),
    "pose": (
        "For each person/character, describe their body pose: "
        "standing/sitting/lying, arm positions, hand gestures, "
        "body orientation (facing camera, profile, back), leg positions. "
        "For each, also provide 'en' (English summary) and "
        "'tags' (e.g., standing, arms_behind_back, looking_at_viewer, from_front)."
    ),
    "expression": (
        "For each person/character, describe their facial expression "
        "and the emotion it conveys. Be specific "
        "(e.g., 'slight smile with narrowed eyes' → 'content/amused'). "
        "For each, also provide 'en' (English summary) and "
        "'tags' (e.g., smile, closed_eyes, blush, happy)."
    ),
    "body_language": (
        "Analyze body language at a psychological level for each person. "
        "Go beyond physical pose description — interpret what their posture, "
        "gestures, personal space, and body orientation communicate: "
        "confidence/insecurity, openness/defensiveness, dominance/submission, "
        "comfort level, attention direction, hidden emotions. "
        "Output as {ja, en, tags}. "
        "tags example: confident_pose, relaxed, leaning_forward, open_stance"
    ),
    "relationship": (
        "Estimate the relationship between characters based on visual cues: "
        "proximity, body orientation toward each other, eye contact, "
        "matching outfits/styles, power dynamics, emotional connection. "
        "Suggest relationship type (e.g., lovers, rivals, parent-child, "
        "strangers, master-servant, comrades). "
        "If only one character, state 'single character'. "
        "Output as {ja, en, tags}. "
        "tags example: couple, holding_hands, eye_contact, close_proximity"
    ),

    # --- Scene analysis ---
    "background": (
        "Describe the background/environment in detail: "
        "location type (indoor/outdoor/abstract), specific setting, "
        "notable objects, spatial depth, and any text or signage visible. "
        "Output as {ja, en, tags}. "
        "tags example: outdoors, blue_sky, city_street, cherry_blossoms, sunset"
    ),
    "composition": (
        "Analyze the image composition: "
        "rule of thirds alignment, focal point location, "
        "leading lines, visual weight distribution, "
        "negative space usage, and overall balance. "
        "Output as {ja, en, tags}. "
        "tags example: rule_of_thirds, centered_composition, dynamic_angle, wide_shot"
    ),
    "lighting": (
        "Analyze the lighting setup: "
        "primary light source direction (top/bottom/left/right/front/back), "
        "light type (natural/artificial/mixed), color temperature, "
        "shadow hardness, rim lighting, and overall contrast level. "
        "Output as {ja, en, tags}. "
        "tags example: dramatic_lighting, rim_light, soft_shadows, golden_hour, backlighting"
    ),
    "color_palette": (
        "Extract the color palette: "
        "list the 3-5 dominant colors (with hex codes if possible), "
        "describe the color harmony type (complementary/analogous/triadic/etc.), "
        "overall color temperature, and saturation level. "
        "Output as {ja, en, tags}. "
        "tags example: warm_colors, pastel, high_saturation, blue_theme, complementary_colors"
    ),
    "camera": (
        "Describe the camera characteristics: "
        "angle (eye level/high/low/bird's eye/worm's eye), "
        "shot type (close-up/medium/full/wide), "
        "perspective (normal/wide-angle/telephoto distortion), "
        "apparent depth of field (shallow/deep). "
        "Output as {ja, en, tags}. "
        "tags example: eye_level, medium_shot, shallow_depth_of_field, from_below"
    ),
    "mood": (
        "Describe the overall mood and atmosphere: "
        "emotional tone (e.g., peaceful, tense, joyful, melancholic), "
        "time of day if discernible, season if applicable, "
        "and any atmospheric effects (fog, rain, glow, etc.). "
        "Output as {ja, en, tags}. "
        "tags example: peaceful, sunset, autumn, atmospheric, lens_flare"
    ),
    "objects": (
        "List all significant objects visible in the image: "
        "props, furniture, vehicles, weapons, food, electronics, "
        "natural elements, etc. For each object, note its position "
        "(foreground/midground/background) and relevance to the scene. "
        "Output as {ja, en, tags}. "
        "tags example: sword, wooden_table, bookshelf, potted_plant, laptop"
    ),
    "spatial_depth": (
        "Analyze the spatial depth and layer structure: "
        "foreground elements, midground elements, background elements. "
        "Describe how depth is achieved (overlapping, size perspective, "
        "atmospheric perspective, blur gradient). "
        "Note any depth-related issues or flat areas. "
        "Output as {ja, en, tags}. "
        "tags example: depth_of_field, atmospheric_perspective, layered_background"
    ),
    "narrative": (
        "Interpret the story or situation depicted: "
        "What is happening? What happened just before this moment? "
        "What might happen next? What is the overall narrative context? "
        "Base interpretations strictly on visible evidence. "
        "Output as {ja, en, tags}. "
        "tags example: school_life, battle_scene, romantic_moment, daily_life"
    ),
    "art_reference": (
        "Identify similarities to known artists, art movements, or specific works: "
        "painting style reminiscent of [artist], color usage similar to [movement], "
        "composition echoing [specific work]. "
        "Include anime/manga artists, game designers, and illustrators if applicable. "
        "Output as {ja, en, tags}. "
        "tags example: makoto_shinkai_style, art_nouveau, studio_ghibli, impressionism"
    ),

    # --- Technique analysis ---
    "effects": (
        "Identify visual effects and post-processing applied: "
        "bloom/glow, lens flare, chromatic aberration, vignette, "
        "motion blur, depth of field blur, grain/noise overlay, "
        "color grading, HDR, glitch effects, particle effects. "
        "Note the intensity and purpose of each effect. "
        "Output as {ja, en, tags}. "
        "tags example: bloom, lens_flare, chromatic_aberration, film_grain, depth_of_field"
    ),
    "lineart": (
        "Analyze the line art characteristics: "
        "line weight (uniform/varied), line quality (clean/sketchy/rough), "
        "outline style (present/absent/selective), hatching/cross-hatching, "
        "line color (black/colored/none), confidence of strokes. "
        "If no visible lineart (e.g., painterly style), describe the edge treatment. "
        "Output as {ja, en, tags}. "
        "tags example: clean_lineart, thick_outlines, no_lineart, sketch_style, hatching"
    ),
    "texture": (
        "Analyze texture rendering techniques: "
        "skin texture (smooth/porous/stylized), fabric texture (silk/cotton/leather), "
        "material rendering (metal/glass/wood/stone), "
        "brush stroke visibility, digital vs. traditional feel, "
        "overall surface quality and consistency. "
        "Output as {ja, en, tags}. "
        "tags example: smooth_skin, detailed_fabric, visible_brushstrokes, photorealistic_texture"
    ),
    "recommended_effects": (
        "Suggest effects and post-processing that could enhance this image: "
        "specific filters, color grading adjustments, "
        "additional visual effects (glow, particles, atmospheric), "
        "compositing suggestions. Explain why each would improve the result. "
        "Output as {ja, en, tags}. "
        "tags example: add_bloom, increase_contrast, color_grading, add_particles"
    ),
    "recommended_composition": (
        "Suggest composition improvements: "
        "cropping adjustments, element repositioning, "
        "better rule-of-thirds alignment, improved focal point, "
        "negative space optimization, framing suggestions. "
        "Be specific about what to change and why. "
        "Output as {ja, en, tags}. "
        "tags example: crop_tighter, lower_camera_angle, add_foreground_element"
    ),

    # --- Quality assurance ---
    "defects": (
        "Inspect for AI generation artifacts and defects: "
        "extra/missing fingers, distorted hands/faces, "
        "asymmetric eyes/ears, text corruption/gibberish, "
        "impossible anatomy, inconsistent shadows, "
        "texture blending errors, duplicate elements. "
        "For each defect, specify location, type, and severity (low/medium/high). "
        "If no defects found, return an empty list."
    ),
    "ai_score": (
        "Rate how obviously AI-generated this image appears on a 1-10 scale. "
        "1 = indistinguishable from real photo/professional art, "
        "10 = immediately recognizable as AI-generated. "
        "Consider: skin texture, hand/finger accuracy, text legibility, "
        "background consistency, lighting coherence, edge artifacts."
    ),
    "intent_check": (
        "Compare this image against the provided original prompt. "
        "Assess: does the image match the intended subject? "
        "Are all requested elements present? "
        "Is the style/mood consistent with the prompt's intent? "
        "List any mismatches or missing elements."
    ),
    "quality": (
        "Evaluate technical quality: "
        "perceived resolution (sharp/soft/pixelated), "
        "noise level (clean/slight/noisy), "
        "color accuracy and dynamic range, "
        "overall professional quality rating (1-10)."
    ),
    "overall_quality": (
        "Rate the overall quality of the image on a 1-10 scale. "
        "1 = amateur/broken, 10 = professional masterpiece. "
        "Consider: composition, color harmony, technical execution, "
        "visual impact, coherence, and polish. Return only the integer."
    ),
    "character_quality": (
        "Rate the character rendering quality on a 1-10 scale. "
        "1 = severely flawed, 10 = perfect professional quality. "
        "Consider: facial accuracy, hand/finger correctness, "
        "proportions, expression believability, hair detail, "
        "skin/material rendering. If no characters, return 0."
    ),
    "consistency": (
        "Check internal consistency of the image: "
        "shadow direction consistency across all elements, "
        "scale/proportion consistency between objects, "
        "perspective consistency (vanishing points), "
        "lighting color consistency, style consistency. "
        "List any contradictions found."
    ),
    "anatomical_check": (
        "Check anatomical accuracy of all characters: "
        "joint angles (elbows, knees, wrists, neck), "
        "body proportions (head-to-body ratio, limb lengths), "
        "hand structure (finger count, joint positions), "
        "facial symmetry, muscle/bone structure plausibility. "
        "List specific issues with location and severity."
    ),
    "nsfw_rating": (
        "Rate the content safety level: "
        "'SFW' (safe for work, no sexual/violent content), "
        "'Suggestive' (mildly provocative but not explicit), "
        "'NSFW' (explicit sexual or graphic violent content). "
        "Also note: partial nudity, gore, drug references, etc."
    ),
    "watermark_detect": (
        "Detect any watermarks, logos, or signatures: "
        "artist signatures, studio logos, AI generation watermarks, "
        "stock photo watermarks, social media watermarks. "
        "For each: location, content/text, and whether it's obtrusive."
    ),

    # --- Dialogue generation ---
    "dialogue_positive": (
        "Based on the scene and characters, generate a short positive/cheerful "
        "dialogue in Japanese. 2-4 lines of conversation that fits the situation. "
        "Use appropriate speech patterns for each character's apparent personality. "
        "The dialogue should feel warm, encouraging, or happy."
    ),
    "dialogue_negative": (
        "Based on the scene and characters, generate a short negative/dark "
        "dialogue in Japanese. 2-4 lines of conversation. "
        "Express frustration, sadness, anger, or conflict. "
        "Match speech patterns to character personalities."
    ),
    "dialogue_serious": (
        "Based on the scene and characters, generate a short serious/dramatic "
        "dialogue in Japanese. 2-4 lines of conversation. "
        "The tone should be grave, determined, or contemplative. "
        "Suitable for a pivotal story moment."
    ),
    "dialogue_joke": (
        "Based on the scene and characters, generate a short humorous "
        "dialogue in Japanese. 2-4 lines of conversation. "
        "Include wordplay, situational comedy, or character-based humor. "
        "The joke should be natural for the setting."
    ),
    "dialogue_sexy": (
        "Based on the scene and characters, generate a short flirtatious/romantic "
        "dialogue in Japanese. 2-4 lines of conversation. "
        "Mildly suggestive but tasteful. Match the apparent relationship "
        "between characters. Keep within general audience boundaries."
    ),
    "dialogue_sexy_limit": (
        "Based on the scene and characters, generate a short provocative "
        "dialogue in Japanese that pushes boundaries while staying within "
        "content policy limits. 2-4 lines. More daring than dialogue_sexy "
        "but not explicit. Use innuendo and suggestive language skillfully."
    ),

    # --- Video only ---
    "timeline": (
        "Create a scene-by-scene timeline with timestamps in seconds. "
        "For each scene: start_sec, end_sec, and a concise description. "
        "Include scene transitions and notable events."
    ),
    "motion": (
        "Evaluate motion/animation quality: "
        "smoothness of movement, frame-to-frame consistency, "
        "natural vs. unnatural motion, any jitter or stuttering, "
        "camera movement quality."
    ),
    "video_defects": (
        "Detect video-specific defects: "
        "physics violations (objects moving impossibly), "
        "morphing artifacts (faces/bodies warping between frames), "
        "flickering, temporal inconsistencies (objects appearing/disappearing), "
        "unnatural deformation. Provide timestamp for each defect."
    ),

    # --- Misc ---
    "text_ocr": (
        "Extract ALL text visible in the image. "
        "Include: signage, labels, watermarks, subtitles, "
        "handwritten text, UI elements. "
        "Preserve original language and layout as much as possible."
    ),
    "summary": (
        "Provide a one-line summary of the image/video content "
        "in Japanese, maximum 50 characters."
    ),
    "exif": (
        "Estimate technical metadata from visible characteristics: "
        "apparent generation tool (Stable Diffusion/Midjourney/DALL-E/Flux/NovelAI/etc.), "
        "estimated model/checkpoint if identifiable from style, "
        "any visible generation parameters (CFG scale, steps, sampler hints), "
        "for photos: estimated camera type, lens focal length, aperture. "
        "If visible text includes generation parameters, extract them."
    ),
}


def build_prompt(
    categories: list[str],
    original_prompt: str | None = None,
    custom_instructions: str | None = None,
) -> str:
    """Assemble a Gemini analysis prompt from requested categories.

    Args:
        categories: List of category IDs to include.
        original_prompt: The original generation prompt (for intent_check).
        custom_instructions: Free-form additional analysis instructions.

    Returns:
        Complete prompt string to send to Gemini alongside the image/video.
    """
    parts: list[str] = [
        "以下の観点でこの画像/動画を分析してください。",
        "結果はJSON形式で、指定されたスキーマに従って出力してください。",
        "",
    ]

    for cat in categories:
        instruction = CATEGORY_INSTRUCTIONS.get(cat)
        if instruction:
            parts.append(f"## {cat}")
            parts.append(instruction)
            parts.append("")

    if original_prompt and "intent_check" in categories:
        parts.append("## 比較対象の元プロンプト:")
        parts.append(f'"{original_prompt}"')
        parts.append("")

    if custom_instructions:
        parts.append("## カスタム分析指示 (custom):")
        parts.append(custom_instructions)
        parts.append("")

    return "\n".join(parts)


def build_custom_prompt(instruction: str) -> str:
    """Build a prompt for fully custom (free-form) analysis.

    Args:
        instruction: User's free-form analysis instruction.

    Returns:
        Complete prompt string for custom analysis.
    """
    return (
        "以下の指示に従って、この画像/動画を分析してください。\n"
        "結果はJSON形式で出力してください。\n\n"
        f"## 分析指示:\n{instruction}"
    )


def compact_result(result: dict, max_chars: int = 100) -> dict:
    """Compress analysis results to minimize Claude token usage.

    Long strings are truncated. Long lists are shortened.
    BilingualField dicts keep 'tags' intact (most useful for ComfyUI),
    truncate 'ja' and 'en'.
    Full results should be saved to file separately.

    Args:
        result: Full analysis result dict.
        max_chars: Maximum characters per string field.

    Returns:
        Compressed result dict.
    """
    compact: dict = {}
    for key, value in result.items():
        if value is None:
            continue
        if isinstance(value, str):
            if len(value) > max_chars:
                compact[key] = value[:max_chars] + "..."
            else:
                compact[key] = value
        elif isinstance(value, list):
            if len(value) > 3:
                compact[key] = value[:3]
                compact[f"_{key}_total"] = len(value)
            else:
                compact[key] = value
        elif isinstance(value, dict):
            # BilingualField: keep tags intact, truncate ja/en
            if "tags" in value and "ja" in value:
                compact[key] = {
                    "ja": (value["ja"][:80] + "..." if len(value.get("ja", "")) > 80 else value.get("ja", "")),
                    "en": (value["en"][:80] + "..." if len(value.get("en", "")) > 80 else value.get("en", "")),
                    "tags": value.get("tags", ""),
                }
            else:
                compact[key] = {
                    k: (v[:80] + "..." if isinstance(v, str) and len(v) > 80 else v)
                    for k, v in value.items()
                }
        else:
            compact[key] = value
    return compact
