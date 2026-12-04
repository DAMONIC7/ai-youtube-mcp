# AI Agent Onboarding Playbook (`AGENT_SETUP.md`)

> **For AI Assistants (Antigravity, Claude, Cursor, Windsurf):**  
> When a user asks you to install, configure, or set up `ai-youtube-mcp`, follow these steps **in exact order**. Do not skip steps, and ask the user only when their manual action is needed (e.g., Google Cloud JSON download or browser login).

---

## Step 1: Python Virtual Environment & Dependencies
1. Create a virtual environment in the project root:
   ```bash
   python -m venv .venv
   ```
2. Install packages from `requirements.txt` into `.venv`:
   - Windows: `.venv\Scripts\pip.exe install -r requirements.txt`
   - macOS/Linux: `.venv/bin/pip install -r requirements.txt`
3. Check if `ffmpeg` is installed (`ffmpeg -version`). If missing, instruct the user to install `ffmpeg` (e.g. `winget install Gyan.FFmpeg` on Windows or `brew install ffmpeg` on macOS).

## Step 2: Configure `.env`
1. Copy `.env.example` to `.env` if `.env` does not exist.
2. Leave `STUDIO_BASE_DIR=` blank to use the built-in standalone `engine/` modules.
3. Ask the user if they have a `GEMINI_API_KEY` (optional; free Pollinations AI works without a key) or a `.wav` file for `VOICE_REF_AUDIO` (optional; `edge-tts` works without it).

## Step 3: Register MCP Server in the AI Client
Add the server to the user's MCP config (`mcp_config.json`, `claude_desktop_config.json`, or `mcp.json`) using the `.venv` Python path:

```json
{
  "mcpServers": {
    "ai-youtube-studio": {
      "command": "<PROJECT_PATH>\\.venv\\Scripts\\python.exe",
      "args": [
        "<PROJECT_PATH>\\server.py"
      ]
    }
  }
}
```

### Optional: Adobe Premiere Pro MCP Integration
If the user wants to edit timelines directly inside **Adobe Premiere Pro** by talking to the AI:
1. They can use `export_premiere_xml` (already built into `ai-youtube-studio`) to generate a Premiere-compatible `.xml` sequence (`File -> Import` in Premiere Pro).
2. Or install/enable an **Adobe Premiere Pro MCP** server alongside `ai-youtube-studio` in the same `mcpServers` config so the AI can both generate assets here and assemble/edit them live in Premiere Pro.

## Step 4: Connect the User's YouTube Channel
1. Run `get_setup_status()` to verify `client_secrets_exists`.
2. If `client_secrets.json` is missing, guide the user:
   - Open [Google Cloud Console](https://console.cloud.google.com/) -> Enable **YouTube Data API v3**.
   - Configure OAuth Consent Screen (**External**), and add their Gmail under **Test users**.
   - Create **OAuth client ID** -> **Desktop app** -> Download JSON -> rename to `client_secrets.json` -> place it in the `ai-youtube-mcp` root folder.
3. Once `client_secrets.json` is in place, call `connect_youtube_channel()` so the user signs in via browser and saves `youtube_token.json` locally.

## Step 5: First Conversational Video Test
Once `get_setup_status()` shows everything ready, let the user produce a video just by talking:
- Example: *"Make a 30-second viral Short about the Porsche 911 GT3 RS in Turkish, export a Premiere XML or render the MP4, and upload it as private."*
- Recommended tool chain:
  1. `generate_viral_script(topic=..., niche=..., language=...)`
  2. `produce_youtube_short(topic=..., niche=..., voice=..., language=...)` (or `search_broll_video` + `synthesize_voice` + `export_premiere_xml`)
  3. `upload_youtube_video(..., privacy="private")`
