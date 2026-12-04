# AI YouTube Studio MCP Server

An end-to-end, **standalone Model Context Protocol (MCP)** server for AI script generation, viral scoring, neural TTS / voice cloning, B-roll harvesting, vertical Shorts rendering, and YouTube upload/scheduling.

Works out-of-the-box with its built-in `engine/` modules (no external engine folder required).

## Features (MCP Tools)

| Tool | Description |
| :--- | :--- |
| `analyze_channel_dna` | Analyzes your authenticated YouTube channel's recent performance (or returns Shorts benchmarks). |
| `generate_viral_script` | Generates structured short-form scripts (Gemini or free Pollinations AI) and predicts viral scores. |
| `synthesize_voice` | Fast neural TTS via `edge-tts` or local AI voice cloning via Coqui `XTTS-v2`. |
| `search_broll_video` | Searches and optionally downloads real-life (non-gameplay) 1080p B-roll clips via `yt-dlp`. |
| `produce_youtube_short` | End-to-end Shorts pipeline (script + TTS voice + B-roll + `ffmpeg` 1080x1920 MP4 render). |
| `upload_youtube_video` | Uploads and schedules videos to YouTube (defaults to `privacy="private"` for safety). |

> **Note:** Video rendering uses `ffmpeg` + `yt-dlp` via Python. Adobe Premiere Pro automation is not bundled in this repository, though you can run a separate Premiere Pro MCP server alongside this one in the same AI client.

---

## Installation (Standalone)

1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *(Make sure `ffmpeg` is installed and available on your system `PATH` for `produce_youtube_short` and B-roll trimming.)*

2. Create your local `.env` file from the template:
   ```bash
   cp .env.example .env
   ```
   All variables are optional in standalone mode:
   - `STUDIO_BASE_DIR`: Leave blank to use the built-in `engine/` modules.
   - `GEMINI_API_KEY`: Optional Gemini API key (free Pollinations AI is used automatically if blank).
   - `VOICE_REF_AUDIO`: Optional `.wav` reference audio path for `XTTS-v2` voice cloning.
   - `DEFAULT_CHANNEL_ID`: Optional default YouTube channel identifier.

3. **Connect Your YouTube Account (for upload & channel analytics):**
   - In [Google Cloud Console](https://console.cloud.google.com/), enable **YouTube Data API v3**, configure the OAuth consent screen (add your Gmail under **Test users**), and create an **OAuth client ID** of type **Desktop app**.
   - Download the JSON file, rename it to `client_secrets.json`, and place it directly inside the `ai-youtube-mcp/` folder.
   - On first upload or channel analysis, your browser will open to sign in with Google and save `youtube_token.json` locally.

4. Test the server locally:
   ```bash
   python server.py
   ```

---

## Connecting to AI Clients (Claude, Antigravity, Cursor, Windsurf, GPT)

Because this server uses the standard **MCP (`stdio`)** protocol, it works out of the box with any MCP-compatible AI client.

### Claude Desktop / Antigravity / Cursor / Windsurf

Add the following entry to your MCP config file (`claude_desktop_config.json`, `mcp_config.json`, or `mcp.json`):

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

### ChatGPT / OpenAI Agents SDK
- **OpenAI Agents SDK (Python):** Connect directly via `MCPServerStdio` pointing to `python server.py`.
- **ChatGPT Web:** ChatGPT web connectors require a remote HTTPS/SSE endpoint, so local `stdio` servers should be used via a local MCP client (Claude Desktop, Antigravity, Cursor) or exposed through a local MCP-to-HTTP bridge.

---

## Security Notice

- Never commit `.env`, `client_secrets.json`, `youtube_token.json`, or personal audio files.
- `.gitignore` is preconfigured to exclude all credentials, tokens, and generated media outputs.
