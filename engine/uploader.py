# -*- coding: utf-8 -*-
"""Standalone YouTube Data API v3 uploader and OAuth2 helper."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]


def get_authenticated_service(
    secrets_dir: Path,
    channel_id: str | None = None,
) -> Any:
    """Authenticate with YouTube Data API v3 using local client_secrets.json."""
    secrets_file = secrets_dir / "client_secrets.json"
    if channel_id:
        token_file = secrets_dir / "tokens" / f"youtube_token_{channel_id}.json"
    else:
        token_file = secrets_dir / "youtube_token.json"

    creds = None
    if token_file.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
        except Exception:
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None

        if not creds:
            if not secrets_file.exists():
                raise FileNotFoundError(
                    f"'{secrets_file}' not found. Download your OAuth 2.0 Desktop App "
                    "credentials from Google Cloud Console and save them as 'client_secrets.json' "
                    f"inside '{secrets_dir}'."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_file), SCOPES)
            creds = flow.run_local_server(port=0)

        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def upload_short(
    secrets_dir: Path,
    video_path: str,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    privacy: str = "private",
    publish_at: str | None = None,
    category_id: str = "22",
    channel_id: str | None = None,
    pinned_comment: str | None = None,
    notify_subscribers: bool = True,
) -> dict[str, Any]:
    """Upload (and optionally schedule) a video to YouTube."""
    youtube = get_authenticated_service(secrets_dir=secrets_dir, channel_id=channel_id)

    status_body: dict[str, Any] = {
        "privacyStatus": "private" if publish_at else privacy,
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status_body["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags or [],
            "categoryId": category_id,
        },
        "status": status_body,
    }

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
        notifySubscribers=notify_subscribers,
    )

    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response.get("id")
    if video_id and pinned_comment:
        try:
            youtube.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {"snippet": {"textOriginal": pinned_comment}},
                    }
                },
            ).execute()
        except Exception:
            pass

    return {
        "video_id": video_id,
        "url": f"https://youtube.com/watch?v={video_id}" if video_id else None,
        "privacy": status_body["privacyStatus"],
        "publish_at": publish_at,
    }
