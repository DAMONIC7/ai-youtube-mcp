# AI YouTube Studio MCP Server

An end-to-end, **standalone Model Context Protocol (MCP)** server for AI script generation, viral scoring, neural TTS / voice cloning, dynamic multi-clip B-roll harvesting, active-word-highlighted Shorts rendering, Premiere Pro XML export, and YouTube upload/scheduling.

> **New here?** Point Antigravity, Claude, or Cursor to this repository and ask it to follow **[AGENT_SETUP.md](AGENT_SETUP.md)** — it will walk you step-by-step through installing dependencies, connecting your YouTube channel, setting up MCP (and optional Premiere Pro workflow), and producing your first video just by chatting.

## Features (9 MCP Tools)

| Tool | Description |
| :--- | :--- |
| `get_setup_status` | Checks Python, `ffmpeg`, `yt-dlp`, `.env`, `client_secrets.json`, and YouTube token readiness. |
| `connect_youtube_channel` | Opens Google OAuth2 browser login to connect your YouTube channel and save your local token. |
| `analyze_channel_dna` | Analyzes your authenticated YouTube channel's recent performance (or returns Shorts benchmarks). |
| `generate_viral_script` | Generates structured short-form scripts (Gemini or free Pollinations AI) and predicts viral scores. |
| `synthesize_voice` | Fast neural TTS via `edge-tts` or local AI voice cloning via Coqui `XTTS-v2`. |
| `search_broll_video` | Searches and optionally downloads real-life (non-gameplay) 1080p B-roll clips via `yt-dlp`. |
| `produce_youtube_short` | End-to-end Shorts pipeline: script + energetic TTS + word-highlighted `.ass` captions + multi-clip B-roll + `ffmpeg` 1080x1920 MP4 render. |
| `export_premiere_xml` | Exports a Premiere Pro-compatible FCP7 `.xml` timeline with video B-roll and voiceover tracks. |
| `upload_youtube_video` | Uploads and schedules videos to YouTube (defaults to `privacy="private"` for safety). |

---

## Quick Start

1. **Install dependencies:**
   ```bash
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```
   *(Make sure `ffmpeg` is installed and on your `PATH`.)*

2. **Create `.env`:**
   ```bash
   cp .env.example .env
   ```

3. **Connect YouTube (`client_secrets.json`):**
   - Enable **YouTube Data API v3** in [Google Cloud Console](https://console.cloud.google.com/), add your Gmail to **Test users**, create a **Desktop app** OAuth Client ID, and save the downloaded JSON as `client_secrets.json` in this folder.

4. **Add to your AI Client (`mcp_config.json` / `claude_desktop_config.json`):**
   ```json
   {
     "mcpServers": {
       "ai-youtube-studio": {
         "command": "C:\\path\\to\\ai-youtube-mcp\\.venv\\Scripts\\python.exe",
         "args": [
           "C:\\path\\to\\ai-youtube-mcp\\server.py"
         ]
       }
     }
   }
   ```
   *(Optional: Pair with an Adobe Premiere Pro MCP server in the same config, or use `export_premiere_xml` to open edits directly in Premiere Pro.)*

---

## Security Notice

- Never commit `.env`, `client_secrets.json`, `youtube_token.json`, or personal audio files.
- `.gitignore` is preconfigured to exclude all credentials, tokens, and generated media outputs.
