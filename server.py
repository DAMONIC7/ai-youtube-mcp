# -*- coding: utf-8 -*-
"""
AI YouTube Studio MCP Server
----------------------------
Standalone Model Context Protocol (MCP) server for AI script generation,
viral scoring, neural TTS / local voice cloning, B-roll harvesting,
vertical Shorts rendering, and YouTube upload/scheduling.

Works out-of-the-box with built-in engine modules, or optionally delegates
to an external STUDIO_BASE_DIR engine if configured in .env.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(PROJECT_ROOT / ".env")

STUDIO_BASE_DIR_RAW = os.getenv("STUDIO_BASE_DIR", "").strip()
STUDIO_BASE_DIR = Path(STUDIO_BASE_DIR_RAW) if STUDIO_BASE_DIR_RAW else None
USE_EXTERNAL_STUDIO = bool(STUDIO_BASE_DIR and STUDIO_BASE_DIR.exists())

if USE_EXTERNAL_STUDIO and str(STUDIO_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_BASE_DIR))

mcp = MCPServer("ai-youtube-studio")


def _secrets_dir() -> Path:
    """Return the directory holding client_secrets.json and YouTube tokens."""
    return STUDIO_BASE_DIR if USE_EXTERNAL_STUDIO and STUDIO_BASE_DIR else PROJECT_ROOT


@mcp.tool()
def analyze_channel_dna(channel_id: str | None = None) -> dict[str, Any]:
    """
    Analyze historical YouTube channel performance, optimal video duration,
    and top performing videos.
    """
    if USE_EXTERNAL_STUDIO:
        from ai_viral_brain import analyze_channel_dna as _external_analyze

        return _external_analyze()

    from engine.viral_brain import analyze_channel_dna as _standalone_analyze

    target_channel = channel_id or os.getenv("DEFAULT_CHANNEL_ID") or None
    return _standalone_analyze(secrets_dir=_secrets_dir(), channel_id=target_channel)


@mcp.tool()
def generate_viral_script(
    topic: str,
    niche: str = "automotive",
    language: str = "tr",
) -> dict[str, Any]:
    """
    Generate a structured short-form video script for a given topic and niche,
    and score its predicted viral performance.
    """
    if USE_EXTERNAL_STUDIO:
        from ai_viral_brain import generate_script_free_ai, predict_viral_score

        story = generate_script_free_ai(topic=topic, niche=niche)
        prediction = predict_viral_score(story)
    else:
        from engine.viral_brain import generate_script_free_ai, predict_viral_score

        story = generate_script_free_ai(topic=topic, niche=niche, language=language)
        prediction = predict_viral_score(story)

    return {"story": story, "viral_prediction": prediction}


@mcp.tool()
async def synthesize_voice(
    text: str,
    mode: str = "edge",
    voice_name: str = "tr-TR-AhmetNeural",
    language: str = "tr",
    output_filename: str = "tts_output",
) -> dict[str, str]:
    """
    Synthesize speech from text.
    - mode='edge': Fast neural TTS using edge-tts (outputs .mp3).
    - mode='clone': Local AI voice cloning using Coqui XTTS-v2 and VOICE_REF_AUDIO (outputs .wav).
    """
    safe_stem = "".join(c for c in output_filename if c.isalnum() or c in ("-", "_")) or "tts_output"

    if mode == "edge":
        import edge_tts

        out_path = OUTPUTS_DIR / f"{safe_stem}.mp3"
        communicate = edge_tts.Communicate(text=text, voice=voice_name)
        await communicate.save(str(out_path))
        return {"status": "ok", "mode": "edge", "output_path": str(out_path)}

    if mode == "clone":
        ref_raw = os.getenv("VOICE_REF_AUDIO", "").strip()
        if not ref_raw:
            raise RuntimeError("VOICE_REF_AUDIO is not set in .env for voice cloning.")
        ref_audio = Path(ref_raw)
        if not ref_audio.exists():
            raise FileNotFoundError(f"Reference audio not found: {ref_audio}")

        os.environ["COQUI_TOS_AGREED"] = "1"
        import torch
        from TTS.api import TTS

        device = "cuda" if torch.cuda.is_available() else "cpu"
        out_path = OUTPUTS_DIR / f"{safe_stem}.wav"

        def _run_xtts() -> None:
            tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
            tts.tts_to_file(
                text=text,
                speaker_wav=str(ref_audio),
                language=language,
                file_path=str(out_path),
            )

        await asyncio.to_thread(_run_xtts)
        return {"status": "ok", "mode": "clone", "device": device, "output_path": str(out_path)}

    raise ValueError("Unsupported mode. Use 'edge' or 'clone'.")


@mcp.tool()
def search_broll_video(
    query: str,
    download: bool = False,
    out_name: str = "broll_clip",
    time_range: str = "*00:12-00:22",
) -> dict[str, Any]:
    """
    Search for real-life (non-gameplay) B-roll footage URL via yt-dlp.
    Optionally downloads a trimmed 1080p MP4 clip when download=True.
    """
    if USE_EXTERNAL_STUDIO:
        from video_broll_harvester import download_broll_clip, find_real_video_url

        url = find_real_video_url(query)
        result: dict[str, Any] = {"query": query, "url": url}
        if download and url:
            clip_path = download_broll_clip(query=query, out_name=out_name, time_range=time_range)
            result["downloaded_path"] = str(clip_path) if clip_path else None
        return result

    from engine.broll import download_broll_clip, find_real_video_url

    url = find_real_video_url(query)
    result = {"query": query, "url": url}
    if download and url:
        clip_path = download_broll_clip(
            query=query,
            out_dir=OUTPUTS_DIR / "broll",
            out_name=out_name,
            time_range=time_range,
        )
        result["downloaded_path"] = str(clip_path) if clip_path else None
    return result


@mcp.tool()
async def produce_youtube_short(
    topic: str,
    niche: str = "automotive",
    voice: str = "tr-TR-AhmetNeural",
    language: str = "tr",
    overwrite: bool = True,
) -> dict[str, Any]:
    """
    End-to-end YouTube Shorts generator: creates a script, scores its viral
    potential, gathers B-roll, mixes TTS audio, and renders the final MP4.
    """
    if USE_EXTERNAL_STUDIO:
        from ai_viral_brain import generate_script_free_ai, predict_viral_score
        from produce_viral_shorts_2_0 import produce_single_viral_short

        story = generate_script_free_ai(topic=topic, niche=niche)
        prediction = predict_viral_score(story)
        video_path = await produce_single_viral_short(story, voice=voice, overwrite=overwrite)
    else:
        from engine.shorts_producer import produce_standalone_short
        from engine.viral_brain import generate_script_free_ai, predict_viral_score

        story = generate_script_free_ai(topic=topic, niche=niche, language=language)
        prediction = predict_viral_score(story)
        slug = "".join(c for c in topic.lower().replace(" ", "_") if c.isalnum() or c == "_")[:40]
        video_path = await produce_standalone_short(
            story=story,
            outputs_dir=OUTPUTS_DIR,
            voice_name=voice,
            slug=slug or "short_output",
        )

    return {
        "status": "ok",
        "title": story.get("title"),
        "viral_score": prediction.get("score"),
        "video_path": str(video_path),
    }


@mcp.tool()
def upload_youtube_video(
    video_path: str,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    privacy: str = "private",
    publish_at: str | None = None,
    channel_id: str | None = None,
    pinned_comment: str | None = None,
) -> dict[str, Any]:
    """
    Upload a rendered video to YouTube using local OAuth credentials.
    Defaults to privacy='private' for safety. Provide publish_at in ISO-8601 UTC
    format (e.g. '2026-12-05T18:00:00Z') to schedule a release.
    """
    video_file = Path(video_path)
    if not video_file.exists():
        raise FileNotFoundError(f"Video file not found: {video_file}")

    target_channel = channel_id or os.getenv("DEFAULT_CHANNEL_ID") or None

    if USE_EXTERNAL_STUDIO:
        from youtube_uploader import upload_short

        response = upload_short(
            video_path=str(video_file),
            title=title,
            description=description,
            tags=tags,
            privacy=privacy,
            publish_at=publish_at,
            channel_id=target_channel,
            pinned_comment=pinned_comment,
        )
    else:
        from engine.uploader import upload_short

        response = upload_short(
            secrets_dir=_secrets_dir(),
            video_path=str(video_file),
            title=title,
            description=description,
            tags=tags,
            privacy=privacy,
            publish_at=publish_at,
            channel_id=target_channel,
            pinned_comment=pinned_comment,
        )

    return {"status": "uploaded", "response": response}


if __name__ == "__main__":
    mcp.run()
