# Zima — Personal Voice Assistant
> Powered by **Kimi AI** + **Edge TTS**

---

## Quick Start

### 1. Prerequisites
- **Python 3.9+** → [python.org/downloads](https://www.python.org/downloads/) *(check "Add Python to PATH")*
- **Moonshot API key** → [platform.moonshot.cn](https://platform.moonshot.cn) *(free tier available)*
- **Microphone** connected and working
- **Internet connection** (for Kimi AI + weather + web search)

### 2. Install & Setup
Double-click **`setup.bat`** — it will:
- Install all Python dependencies
- Ask for your Moonshot API key and save it automatically

### 3. Run Zima
```
python zima.py
```

### 4. (Optional) Start on Boot
Double-click **`add_to_startup.bat`** — Zima will launch minimized every time you log into Windows.

---

## How to Use

| Step | What to do |
|------|-----------|
| 1 | Say **"Zima"** to wake the assistant |
| 2 | Wait for the *"Yes?"* response |
| 3 | Say your command naturally |
| 4 | Zima responds and acts |

### Example Commands

| What you say | What happens |
|---|---|
| "Zima, open Chrome" | Launches Google Chrome |
| "Zima, what's the weather in Buenos Aires?" | Reads current conditions |
| "Zima, what time is it?" | Tells current time & date |
| "Zima, search for Python tutorials" | Opens Google search |
| "Zima, play lo-fi music" | Opens YouTube search |
| "Zima, remind me to take a break in 30 minutes" | Sets an in-app reminder |
| "Zima, open Spotify" | Launches Spotify |
| "Zima, goodbye" | Shuts down the assistant |

> **Tip:** You can combine the wake word and command in one breath:  
> *"Zima, open Notepad"* works without waiting for *"Yes?"*

---

## Customization (edit `zima.py`)

| Setting | Variable | Default |
|---|---|---|
| Wake word | `WAKE_WORD` | `"zima"` |
| How Zima addresses you | `YOUR_NAME` | `"sir"` |
| Voice | `VOICE_NAME` | `"en-AU-WilliamMultilingualNeural"` |
| Default weather city | `WEATHER_CITY` | *(auto-detect)* |

### Add More Apps
In the `APP_MAP` dictionary, add entries like:
```python
"zoom"  : "zoom.exe",
"slack" : "slack.exe",
"obs"   : "obs64.exe",
```

### Change the Voice
Run `preview_voices.py` to audition all available Edge TTS voices, then update `VOICE_NAME` in `zima.py`.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| *"No module named pyaudio"* | Run: `pip install pipwin` then `pipwin install pyaudio` |
| *"MOONSHOT_API_KEY not set"* | Run `setup.bat` again, or set it in System → Environment Variables |
| Microphone not working | Check Windows Privacy settings → Microphone → Allow apps |
| Wake word not detected | Speak clearly; adjust `r.pause_threshold` in `wait_for_wake_word()` |
| Zima mishears commands | Reduce background noise; try a headset microphone |

---

## Project Structure

```
zima_project/
├── zima.py            ← Main assistant (edit this to customize)
├── requirements.txt   ← Python dependencies
├── setup.bat          ← One-click setup for Windows
├── add_to_startup.bat ← Makes Zima launch on login
├── preview_voices.py  ← Browse and audition Edge TTS voices
└── README.md          ← This file
```

---

*Built with ❤️ using Kimi AI by Moonshot*
