# -*- coding: utf-8 -*-
"""Standalone AI script generator, viral scorer, and channel DNA analyzer."""

from __future__ import annotations

import json
import os
import random
import re
from pathlib import Path
from typing import Any

import requests


def _parse_iso_duration(pt_str: str) -> int:
    """Convert ISO-8601 duration (e.g. PT32S) to total seconds."""
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", pt_str or "")
    if not m:
        return 30
    hours = int(m.group(1) or 0)
    minutes = int(m.group(2) or 0)
    seconds = int(m.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def analyze_channel_dna(secrets_dir: Path, channel_id: str | None = None) -> dict[str, Any]:
    """
    Analyze the authenticated user's YouTube channel performance using
    YouTube Data API v3. Falls back to baseline benchmarks if not authenticated yet.
    """
    try:
        from engine.uploader import get_authenticated_service

        youtube = get_authenticated_service(secrets_dir=secrets_dir, channel_id=channel_id)
        ch_resp = youtube.channels().list(part="snippet,contentDetails,statistics", mine=True).execute()
        items = ch_resp.get("items") or []
        if not items:
            raise RuntimeError("No YouTube channel found for the authenticated account.")

        ch = items[0]
        uploads_id = ch["contentDetails"]["relatedPlaylists"]["uploads"]
        pl_resp = youtube.playlistItems().list(
            part="contentDetails", playlistId=uploads_id, maxResults=25
        ).execute()
        video_ids = [it["contentDetails"]["videoId"] for it in pl_resp.get("items", [])]

        videos: list[dict[str, Any]] = []
        if video_ids:
            v_resp = youtube.videos().list(
                part="snippet,contentDetails,statistics", id=",".join(video_ids)
            ).execute()
            for v in v_resp.get("items", []):
                stats = v.get("statistics", {})
                videos.append({
                    "id": v["id"],
                    "title": v["snippet"]["title"],
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                    "duration_sec": _parse_iso_duration(v["contentDetails"].get("duration", "PT30S")),
                })

        total_views = sum(v["views"] for v in videos)
        avg_views = int(total_views / len(videos)) if videos else 0
        top_videos = sorted(videos, key=lambda x: x["views"], reverse=True)[:5]

        return {
            "source": "youtube_api",
            "channel_title": ch["snippet"]["title"],
            "subscriber_count": int(ch["statistics"].get("subscriberCount", 0)),
            "analyzed_videos": len(videos),
            "total_views_sample": total_views,
            "avg_views": avg_views,
            "top_videos": top_videos,
        }
    except Exception as exc:
        return {
            "source": "baseline_fallback",
            "note": f"Could not fetch live YouTube channel stats ({exc}). Returning Shorts benchmarks.",
            "optimal_duration_range": [24, 34],
            "target_word_count": [65, 85],
            "winning_structure": [
                "0-2.5s: Pattern-interrupt hook (no 'Did you know?')",
                "2.5-22s: Fast-paced factual storytelling with concrete numbers",
                "22-30s: Polarizing debate question + seamless loop ending",
            ],
        }


def predict_viral_score(story: dict[str, Any]) -> dict[str, Any]:
    """Score a short-form script based on hook strength, pacing, and word count."""
    full_text = " ".join(
        str(story.get(k, "")).strip() for k in ("hook", "body", "debate", "loop_end")
    ).strip()
    words = len(full_text.split())
    est_sec = round(words / 2.6, 1)

    score = 60
    breakdown: list[str] = []

    if 60 <= words <= 90:
        score += 20
        breakdown.append(f"+20: Optimal word count ({words} words, ~{est_sec}s)")
    else:
        score += 5
        breakdown.append(f"+5: Word count ({words} words, ~{est_sec}s) outside 60-90 ideal range")

    hook = str(story.get("hook", "")).lower()
    if hook and "did you know" not in hook and "biliyor muydunuz" not in hook:
        score += 10
        breakdown.append("+10: Strong direct hook without cliché opener")

    if story.get("pinned_comment") and story.get("debate"):
        score += 10
        breakdown.append("+10: Includes debate prompt and pinned comment CTA")

    return {
        "score": min(score, 100),
        "word_count": words,
        "estimated_duration_sec": est_sec,
        "breakdown": breakdown,
    }


def _extract_json(raw: str, topic: str) -> dict[str, Any]:
    """Parse JSON from LLM output with a safe fallback."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE | re.MULTILINE)
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict) and data.get("hook"):
            return data
    except Exception:
        pass

    return {
        "title": f"{topic} — The Hidden Story #Shorts",
        "hook": f"Almost nobody knows the real reason behind {topic}.",
        "body": (
            f"When engineers first tested {topic}, the numbers shocked everyone. "
            "Within seconds, every assumption about performance was rewritten."
        ),
        "debate": "Would you trust this over modern tech? Drop your take below.",
        "loop_end": "And that is why the story starts right here:",
        "pinned_comment": f"What is your honest opinion on {topic}?",
        "queries": [f"{topic} real life", f"{topic} close up"],
    }


def generate_script_free_ai(topic: str, niche: str = "general", language: str = "tr") -> dict[str, Any]:
    """
    Generate a structured YouTube Shorts script using Gemini (if GEMINI_API_KEY is set)
    or the free Pollinations text endpoint (no API key required).
    """
    lang_label = "Turkish" if language.lower().startswith("tr") else "English"
    system_prompt = (
        "You are an expert YouTube Shorts scriptwriter. "
        "Return ONLY valid JSON with keys: title, hook, body, debate, loop_end, pinned_comment, queries (list of 4 English stock/video search queries)."
    )
    user_prompt = (
        f"Topic: {topic}\nNiche: {niche}\nLanguage for script text: {lang_label}\n"
        "Target 65-85 words total across hook + body + debate + loop_end (~25-32 seconds spoken). "
        "Avoid cliché openers like 'Did you know'."
    )

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            resp = requests.post(
                url,
                json={
                    "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                    "generationConfig": {"temperature": 0.75, "responseMimeType": "application/json"},
                },
                timeout=20,
            )
            if resp.status_code == 200:
                txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                return _extract_json(txt, topic)
        except Exception:
            pass

    try:
        resp = requests.post(
            "https://text.pollinations.ai/",
            json={
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "model": "openai",
                "jsonMode": True,
                "seed": random.randint(1, 99999),
            },
            timeout=25,
        )
        if resp.status_code == 200 and resp.text.strip():
            return _extract_json(resp.text, topic)
    except Exception:
        pass

    return _extract_json("", topic)
