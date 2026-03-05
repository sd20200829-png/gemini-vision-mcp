"""Video frame extraction utilities using OpenCV."""

from __future__ import annotations

import logging
from pathlib import Path

import cv2

logger = logging.getLogger(__name__)


def extract_key_frames(
    video_path: str,
    interval_sec: float = 5.0,
    max_frames: int = 20,
    output_dir: Path | None = None,
) -> list[str]:
    """Extract key frames from a video at regular intervals.

    Args:
        video_path: Absolute path to the video file.
        interval_sec: Seconds between frame captures.
        max_frames: Maximum number of frames to extract.
        output_dir: Directory to save frame images. Defaults to
                    ``<video_dir>/<video_stem>_frames/``.

    Returns:
        List of absolute paths to extracted frame images (JPEG).
    """
    video = Path(video_path)
    if output_dir is None:
        output_dir = video.parent / f"{video.stem}_frames"
    output_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        logger.error("Cannot open video: %s", video_path)
        return []

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0  # fallback
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps

    logger.info(
        "Video: %.1fs, %.1f fps, %d frames. Extracting every %.1fs (max %d)",
        duration, fps, total_frames, interval_sec, max_frames,
    )

    frame_interval = int(fps * interval_sec)
    if frame_interval < 1:
        frame_interval = 1

    frame_paths: list[str] = []
    frame_idx = 0

    while cap.isOpened() and len(frame_paths) < max_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if not ret:
            break

        timestamp = frame_idx / fps
        out_name = f"frame_{timestamp:06.1f}s.jpg"
        out_path = str(output_dir / out_name)
        cv2.imwrite(out_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        frame_paths.append(out_path)

        frame_idx += frame_interval

    cap.release()
    logger.info("Extracted %d frames to %s", len(frame_paths), output_dir)
    return frame_paths


def get_video_info(video_path: str) -> dict:
    """Get basic video metadata.

    Returns:
        Dict with fps, total_frames, duration_sec, width, height.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {"error": f"Cannot open: {video_path}"}

    fps = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    return {
        "fps": fps,
        "total_frames": total,
        "duration_sec": round(total / fps, 2) if fps > 0 else 0,
        "width": w,
        "height": h,
    }
