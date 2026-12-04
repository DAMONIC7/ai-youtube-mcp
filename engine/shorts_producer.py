# -*- coding: utf-8 -*-
"""Standalone Shorts producer: AI script + edge-tts voiceover + yt-dlp B-roll + ffmpeg render."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

import edge_tts

from engine.broll import download_broll_clip


def _get_audio_duration(audio_path: Path) -> float:
    """Measure audio duration via ffprobe, defaulting to 28.0s if unavailable."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return max(float(res.stdout.strip()), 5.0)
    except Exception:
        return 28.0


async def produce_standalone_short(
    story: dict[str, Any],
    outputs_dir: Path,
    voice_name: str = "tr-TR-AhmetNeural",
    slug: str = "short_output",
) -> Path:
    """Render a vertical 1080x1920 MP4 Short from script, TTS audio, and B-roll."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed or not on PATH.")

    outputs_dir.mkdir(parents=True, exist_ok=True)
    safe_slug = "".join(c for c in slug if c.isalnum() or c in ("-", "_")) or "short_output"

    spoken_text = " ".join(
        str(story.get(k, "")).strip() for k in ("hook", "body", "debate", "loop_end")
    ).strip()

    audio_path = outputs_dir / f"{safe_slug}_voice.mp3"
    communicate = edge_tts.Communicate(text=spoken_text, voice=voice_name)
    await communicate.save(str(audio_path))
    duration = _get_audio_duration(audio_path)

    queries = story.get("queries") or [story.get("title") or safe_slug]
    broll_path = download_broll_clip(
        query=str(queries[0]),
        out_dir=outputs_dir / "broll",
        out_name=f"{safe_slug}_broll",
    )

    final_mp4 = outputs_dir / f"{safe_slug}.mp4"

    if broll_path and broll_path.exists():
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", str(broll_path),
            "-i", str(audio_path),
            "-t", f"{duration:.2f}",
            "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(final_mp4),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=0x111827:s=1080x1920:d={duration:.2f}",
            "-i", str(audio_path),
            "-c:v", "libx264", "-preset", "fast",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(final_mp4),
        ]

    subprocess.run(cmd, check=True, capture_output=True)
    return final_mp4
