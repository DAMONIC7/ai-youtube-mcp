# AI YouTube Studio MCP Server

An end-to-end **Model Context Protocol (MCP)** server that turns local video-production, voice-cloning, B-roll harvesting, and YouTube upload pipelines into standardized AI agent tools.

## Features (MCP Tools)

| Tool | Description |
| :--- | :--- |
| `analyze_channel_dna` | Analyzes historical channel performance, optimal video duration, and viral outliers. |
| `generate_viral_script` | Generates structured short-form scripts and predicts viral scores. |
| `synthesize_voice` | Fast neural TTS via `edge-tts` or local AI voice cloning via Coqui `XTTS-v2`. |
| `search_broll_video` | Searches and optionally downloads real-life (non-gameplay) 1080p B-roll clips via `yt-dlp`. |
| `produce_youtube_short` | End-to-end Python Shorts pipeline (script + voice + B-roll + captions + MP4 render). |
| `upload_youtube_video` | Uploads and schedules videos to YouTube (defaults to `privacy="private"` for safety). |

> **Note:** Video editing and rendering in this server run through the local Python pipeline (`produce_youtube_short`). Adobe Premiere Pro automation is not bundled in this repository, though you can run a separate Premiere Pro MCP server alongside this one in the same AI client.

---

## Installation

1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create your local `.env` file from the template:
   ```bash
   cp .env.example .env
   ```
   Fill in your local paths inside `.env`:
   - `STUDIO_BASE_DIR`: Path to your local video engine directory (e.g. `D:\dazzling-nobel`)
   - `VOICE_REF_AUDIO`: Optional `.wav` reference audio path for `XTTS-v2` voice cloning
   - `DEFAULT_CHANNEL_ID`: Optional default YouTube channel identifier

3. Test the server locally:
   ```bash
   python server.py
   ```

---

## Connecting to AI Clients (Claude, Antigravity, Cursor, Windsurf, GPT)

Because this server uses the standard **MCP (`stdio`)** protocol, it works out of the box with any MCP-compatible AI client.

### Claude Desktop (`claude_desktop_config.json`)
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

Add the following entry (replace the path with your local folder):

```json
{
  "mcpServers": {
    "ai-youtube-studio": {
      "command": "python",
      "args": [
        "C:\\path\\to\\ai-youtube-mcp\\server.py"
      ]
    }
  }
}
```

### Cursor / Windsurf / Antigravity
Add the exact same `mcpServers` block above to your client's MCP configuration file (`mcp.json` / `mcp_config.json`) and restart the client.

### ChatGPT / OpenAI Agents SDK
- **OpenAI Agents SDK (Python):** Connect directly via `MCPServerStdio` pointing to `python server.py`.
- **ChatGPT Web:** ChatGPT web connectors require a remote HTTPS/SSE endpoint, so local `stdio` servers should be used via a local MCP client (Claude Desktop, Antigravity, Cursor) or exposed through a local MCP-to-HTTP bridge.

---

## Security Notice

- Never commit `.env`, `client_secrets.json`, `youtube_token.json`, or personal audio files.
- `.gitignore` is preconfigured to exclude all credentials, tokens, and generated media outputs.
