<!-- From: C:\MyStuff\Coding\Zima\AGENTS.md -->
# AGENTS.md — Zima Voice Assistant

> This file is intended for AI coding agents. It assumes you know nothing about this project.

---

## Project Overview

**Zima** is a Windows-only, single-file personal voice assistant powered by the **Kimi AI API** (Moonshot AI) and **Edge TTS** (text-to-speech). It runs locally on a Windows PC, continuously listens for a configurable wake word (default: "zima"), transcribes the user's speech via Google Speech Recognition, sends the command to Kimi, parses action directives from Kimi's response, executes the corresponding Windows actions, and speaks the reply aloud.

The project is intentionally small and monolithic — the entire assistant fits in one Python file (`zima.py`, ~449 lines). There are no tests, no build step, no linter configuration, and no CI/CD pipeline. It is designed as a personal desktop tool, not a production service.

A companion script, `preview_voices.py`, provides an interactive CLI to audition Edge TTS voices and save favorites to `voice_picks.txt`.

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.9+ |
| AI Backend | Moonshot Kimi API (`openai` SDK with custom base URL) |
| Speech-to-Text | Google Speech Recognition via `SpeechRecognition` + PyAudio |
| Text-to-Speech | Microsoft Edge TTS (`edge-tts`) + `pygame` for audio playback |
| Web / HTTP | `requests`, `webbrowser` (stdlib) |
| Async | `asyncio` (used only for Edge TTS generation) |
| Threading | `threading` (used for reminder timers and system tray) |
| System Tray | `pystray` + `Pillow` (custom-generated "Z" icon) |
| OS Actions | `subprocess`, `webbrowser`, `os`, `sys`, `ctypes` |

All external services require an active internet connection:
- Kimi API (moonshot.cn)
- Google Speech Recognition (Google's public STT endpoint)
- Edge TTS (Microsoft's online TTS service)
- Weather data (`wttr.in`)

---

## Project Structure

```
.
├── zima.py              ← Main assistant (~449 lines, monolithic)
├── requirements.txt     ← Python dependencies
├── setup.bat            ← One-click Windows setup (installs deps + saves API key)
├── add_to_startup.bat   ← Creates a launcher in Windows Startup folder
├── preview_voices.py    ← Interactive tool to audition Edge TTS voices
├── voice_picks.txt      ← Saved voice selections from preview_voices.py
├── README.md            ← Human-facing documentation
├── CLAUDE.md            ← Claude Code specific guidance
└── AGENTS.md            ← This file
```

There are **no sub-packages, no modules, no entry points, and no configuration files** like `pyproject.toml`, `setup.py`, `package.json`, or `Cargo.toml`. The project is flat by design.

---

## Build and Test Commands

**No build step exists.**

| Task | Command |
|------|---------|
| Install dependencies | `pip install -r requirements.txt` |
| One-time Windows setup | Double-click `setup.bat` (installs deps + prompts for API key) |
| Run the assistant | `python zima.py` |
| Preview TTS voices | `python preview_voices.py` |
| Add to Windows startup | Double-click `add_to_startup.bat` |

**There are no automated tests.** Validation is manual: run the script, say the wake word, and verify the response.

---

## Runtime Architecture & Data Flow

```
User speaks
  → wait_for_wake_word()   # PyAudio + Google Speech Recognition (continuous)
  → listen()               # Captures the command after wake word
  → process_command()      # Sends to Kimi API with conversation history
  → dispatch_action()      # Parses ACTION:{...} JSON blocks from Kimi's text
  → Windows action         # subprocess / webbrowser / requests / threading
  → speak()                # edge-tts generates MP3 → pygame plays it
```

### Key Sections in `zima.py`

| Lines | Content |
|-------|---------|
| 37–65 | **Configuration constants** — `WAKE_WORD`, `YOUR_NAME`, `ASSISTANT_NAME`, `VOICE_NAME`, `WEATHER_CITY`, and `APP_MAP` (voice label → Windows executable). Edit these to customize behavior. |
| 74–113 | **System tray & window helpers** — `_create_tray_image()`, `_show_console()`, `_hide_console()`, `_run_tray()`. Hides the console on startup and adds a blue "Z" tray icon with Show / Hide / Exit menu items. |
| 125–134 | **Kimi client init**, `conversation_history` list, and `SYSTEM_PROMPT`. The system prompt defines Zima's personality (witty, dry-humored, concise) and teaches Kimi the `ACTION:{...}` response grammar. |
| 173–233 | **Speech utilities** — `_speak_async()`, `speak()`, `listen()`, `wait_for_wake_word()`. |
| 239–326 | **Action handlers** — `action_open_app`, `action_web_search`, `action_weather`, `action_time`, `action_play_music`, `action_reminder`, and the router `dispatch_action()`. |
| 332–367 | **Kimi brain** — `process_command()` sends the user message, appends to history, parses the response for an `ACTION:{...}` block, dispatches it, and returns the final spoken text. |
| 373–389 | **Startup greeting** — `greet()` chooses a time-appropriate random greeting. |
| 395–445 | **Main loop** — `main()` hides the console, starts the tray icon, then runs the infinite wake-word → command → respond cycle. |

### Action Types

Kimi can emit seven action types on the final line of its response as `ACTION:{"action": "...", ...}`:

| Action | Handler | What it does |
|--------|---------|--------------|
| `open_app` | `action_open_app()` | Looks up the app in `APP_MAP` and launches it via `subprocess.Popen`. Falls back to running the raw name directly. |
| `web_search` | `action_web_search()` | Opens a Google search in the default browser. |
| `weather` | `action_weather()` | Queries `wttr.in` and returns the current conditions string. |
| `time` | `action_time()` | Returns the local time and date in a friendly format. |
| `play_music` | `action_play_music()` | Opens YouTube search; falls back to Windows Media Player if no query given. |
| `reminder` | `action_reminder()` | Spawns a daemon thread that sleeps N minutes then calls `speak()`. |
| `shutdown` | `dispatch_action()` | Speaks a goodbye message and calls `sys.exit(0)`. |

### System Tray Behavior

On startup, `main()` immediately hides the console window via `ctypes.windll.user32.ShowWindow()` and launches a `pystray.Icon` in a daemon thread. The tray icon is a 64×64 blue square with a white "Z" rendered via Pillow. The menu provides three items:
- **Show** — restores the console window
- **Hide** — minimizes the console window again
- **Exit** — sets `_exit_event`, stops the icon, and breaks the main loop

The `_exit_event` (`threading.Event`) is shared between the tray thread and the main loop so that clicking "Exit" gracefully shuts down the assistant.

---

## Code Style Guidelines

The codebase follows an informal but consistent style:

- **No linter / formatter is enforced.**
- Indentation is **4 spaces**.
- Constants use `UPPER_SNAKE_CASE`.
- Functions use `lower_snake_case`.
- Type hints are used sporadically (function signatures have `: str`, `: int`, `: list[dict]`, etc.).
- Sections are visually separated with ASCII comment banners (e.g., `# ─────────────────────────────────────────────`).
- The module-level docstring at the top uses a box-drawing ASCII art header.
- `import` statements are grouped: stdlib first, then third-party.
- String formatting uses f-strings exclusively.
- Error handling is pragmatic: broad `except Exception` is used in non-critical paths (e.g. speech recognition failures), while specific exceptions (`requests.RequestException`, `json.JSONDecodeError`) are caught at API boundaries.

When editing, **preserve the existing visual section banners** and keep the monolithic structure. Do not introduce new files or modules unless explicitly asked.

---

## Configuration

All user-facing customization is done by editing the hardcoded constants at the top of `zima.py` (lines 37–65):

| Variable | Default | Purpose |
|----------|---------|---------|
| `WAKE_WORD` | `"zima"` | The word the assistant listens for continuously. |
| `YOUR_NAME` | `"sir"` | How Zima addresses the user in spoken responses. |
| `ASSISTANT_NAME` | `"Zima"` | Printed in console brackets and used in some spoken lines. |
| `VOICE_NAME` | `"en-AU-WilliamMultilingualNeural"` | Edge TTS voice used for speech output. |
| `WEATHER_CITY` | `""` | Default city for weather queries; auto-detects if left empty. |
| `APP_MAP` | See `zima.py` | Dictionary mapping spoken labels to Windows executable names or `ms-settings:` URIs. |

**API Key:** The Moonshot API key must be available as the environment variable `MOONSHOT_API_KEY`. `setup.bat` writes it permanently via `setx` on Windows. If missing, `zima.py` prints an error and exits immediately.

---

## Extending the Assistant

### Add a New App
Insert a new key-value pair into `APP_MAP` near line 44:
```python
"obs"  : "obs64.exe",
```

### Add a New Action Type
1. Add a new handler function (e.g., `action_my_feature(...)`).
2. Add a branch in `dispatch_action()` to route to it.
3. Update `SYSTEM_PROMPT` (line 140) to teach Kimi the new action syntax so it knows when to emit it.

### Change Personality or Grammar
Edit `SYSTEM_PROMPT` directly. Keep the rules about `ACTION:{...}` on the final line intact, or the action parser will break.

### Change the Voice
Run `python preview_voices.py` to interactively audition voices. Favorites are appended to `voice_picks.txt`. Copy the desired voice name into `VOICE_NAME` in `zima.py`.

---

## Dependencies

Declared in `requirements.txt`:

```
openai>=1.0.0
SpeechRecognition>=3.10.0
edge-tts>=6.1.9
pygame>=2.0.0
pyaudio>=0.2.13
requests>=2.31.0
pystray>=0.19.0
Pillow>=9.0.0
```

**PyAudio on Windows** is notoriously fragile. `setup.bat` attempts a normal `pip install pyaudio` first; if that fails, it falls back to `pipwin install pyaudio`. If both fail, it instructs the user to download a pre-built wheel manually.

---

## Security Considerations

- **API Key Exposure:** The Moonshot API key is stored as a **persistent Windows user environment variable** (`setx`). It is visible to all processes running under the user account. There is no secrets manager or vault.
- **Shell Execution:** `action_open_app()` calls `subprocess.Popen(..., shell=True)` with user-provided input (via speech transcription). While `APP_MAP` provides a whitelist, the fallback path attempts to run whatever the user said directly. This is a command-injection risk surface.
- **No Input Sanitization:** User speech is sent directly to the Kimi API and parsed as JSON with `json.loads()`. Malformed responses are caught, but there is no schema validation.
- **Network Dependencies:** All speech recognition, AI reasoning, and TTS happen over the public internet. No traffic is proxied or cached locally.
- **No Authentication / Authorization:** Anyone with microphone access to the PC can trigger the assistant.
- **Console Hiding:** The assistant hides its own console window on startup. This is a UX choice, not a security feature; the window can be restored via the tray icon.

---

## Troubleshooting Notes

| Symptom | Likely Cause |
|---------|--------------|
| `"No module named pyaudio"` | PyAudio wheel missing. Run `pip install pipwin && pipwin install pyaudio`. |
| `"MOONSHOT_API_KEY not set"` | Environment variable missing. Re-run `setup.bat` or set it manually. |
| Microphone not working | Windows Privacy settings → Microphone → Allow desktop apps. |
| Wake word missed | Adjust `r.pause_threshold` in `wait_for_wake_word()` (line 215). |
| Misheard commands | Reduce background noise; use a headset; adjust `r.adjust_for_ambient_noise` duration. |
| TTS audio not playing | `pygame.mixer` may fail if another app holds the audio device. |
| Tray icon not appearing | `pystray` requires a working Windows shell; some remote sessions suppress tray icons. |

---

*Last updated: based on project state as of the latest exploration.*
