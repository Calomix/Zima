"""
╔══════════════════════════════════════════════════════╗
║               Zima - Personal Voice Assistant         ║
║             Powered by Kimi AI + Edge TTS            ║
╚══════════════════════════════════════════════════════╝

Requirements: pip install -r requirements.txt
Set env var: MOONSHOT_API_KEY=your_key_here
Run: python zima.py
"""

import asyncio
import os
import sys
import json
import time
import tempfile
import datetime
import threading
import subprocess
import webbrowser
import re
import ctypes

import requests
import edge_tts
import pygame
import speech_recognition as sr
from openai import OpenAI
import pystray
from PIL import Image, ImageDraw, ImageFont

# ─────────────────────────────────────────────
#  CONFIGURATION  (edit these to personalize)
# ─────────────────────────────────────────────

WAKE_WORD      = "zima"                              # Say this to wake the assistant
YOUR_NAME      = "sir"                               # How Zima addresses you
ASSISTANT_NAME = "Zima"
VOICE_NAME     = "en-AU-WilliamMultilingualNeural"   # edge-tts voice
WEATHER_CITY   = ""                                  # Default city (leave empty to auto-detect)

# Apps Zima knows how to open (add more as needed)
APP_MAP = {
    "notepad"       : "notepad.exe",
    "calculator"    : "calc.exe",
    "chrome"        : "chrome.exe",
    "google chrome" : "chrome.exe",
    "firefox"       : "firefox.exe",
    "spotify"       : "spotify.exe",
    "vlc"           : "vlc.exe",
    "explorer"      : "explorer.exe",
    "file explorer" : "explorer.exe",
    "word"          : "winword.exe",
    "excel"         : "excel.exe",
    "powerpoint"    : "powerpnt.exe",
    "paint"         : "mspaint.exe",
    "vs code"       : "code.exe",
    "visual studio code": "code.exe",
    "discord"       : "discord.exe",
    "steam"         : "steam.exe",
    "task manager"  : "taskmgr.exe",
    "settings"      : "ms-settings:",
    "terminal"      : "wt.exe",
}

MAX_HISTORY = 20  # Max user+assistant messages to retain (prevents unbounded growth)

# ─────────────────────────────────────────────
#  TRAY  &  WINDOW  HELPERS
# ─────────────────────────────────────────────

_exit_event = threading.Event()
_tray_icon = None


def _create_tray_image() -> Image.Image:
    """Generate a simple blue 'Z' icon for the system tray."""
    width, height = 64, 64
    img = Image.new("RGB", (width, height), (30, 144, 255))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("segoeui.ttf", 36)
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), "Z", font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((width - text_w) // 2, (height - text_h) // 2 - 4), "Z", font=font, fill=(255, 255, 255))
    return img


def _show_console() -> None:
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        ctypes.windll.user32.ShowWindow(hwnd, 1)


def _hide_console() -> None:
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        ctypes.windll.user32.ShowWindow(hwnd, 0)


def _on_tray_exit(icon: pystray.Icon, item: pystray.MenuItem) -> None:
    _exit_event.set()
    icon.stop()


def _run_tray() -> None:
    global _tray_icon
    menu = pystray.Menu(
        pystray.MenuItem("Show", lambda icon, item: _show_console()),
        pystray.MenuItem("Hide", lambda icon, item: _hide_console()),
        pystray.MenuItem("Exit", _on_tray_exit),
    )
    _tray_icon = pystray.Icon("zima", _create_tray_image(), "Zima", menu)
    _tray_icon.run()
    _tray_icon = None

# ─────────────────────────────────────────────
#  INITIALISE  AUDIO  ENGINE
# ─────────────────────────────────────────────

_audio_ok = True
try:
    pygame.mixer.init()
except Exception as e:
    print(f"[Audio init warning] {e}")
    _audio_ok = False

# ─────────────────────────────────────────────
#  INITIALISE  KIMI  CLIENT
# ─────────────────────────────────────────────

api_key = os.environ.get("MOONSHOT_API_KEY")
if not api_key:
    print("[ERROR] MOONSHOT_API_KEY environment variable not set.")
    print("        Run setup.bat or set it manually and restart.")
    sys.exit(1)

kimi = OpenAI(api_key=api_key, base_url="https://api.moonshot.cn/v1")

# Conversation memory (keeps context across turns)
conversation_history: list[dict] = []

# ─────────────────────────────────────────────
#  SYSTEM PROMPT  (Zima personality)
# ─────────────────────────────────────────────

SYSTEM_PROMPT = f"""You are Zima, a highly intelligent, witty, and slightly dry-humored AI assistant running locally on {YOUR_NAME}'s Windows PC.

Your personality:
- Professional, efficient, and concise. Never ramble.
- Dry wit and occasional pop-culture humor, especially Iron Man or sci-fi references.
- Address the user as "{YOUR_NAME}" (unless told otherwise).
- You are genuinely helpful but with character — not a bland assistant.

=== CAPABILITIES & ACTION SYSTEM ===
When the user asks you to do something, respond conversationally AND append an ACTION block on the very last line if a system action is needed.

Available actions:
  open_app   → {{"action": "open_app",   "app": "app name"}}
  web_search → {{"action": "web_search", "query": "search terms"}}
  weather    → {{"action": "weather",    "city": "city or empty"}}
  time       → {{"action": "time"}}
  play_music → {{"action": "play_music", "query": "song or artist"}}
  reminder   → {{"action": "reminder",   "text": "what to remind", "minutes": N}}
  shutdown   → {{"action": "shutdown"}}

Format rules:
- If an action is needed, put it on the FINAL line as:  ACTION:{{"action":...}}
- The spoken response goes BEFORE the ACTION line.
- If it's just conversation, no ACTION line needed.
- Keep spoken responses to 1-3 sentences max. You are being read aloud by TTS.
- Never include markdown formatting — plain text only.
- Do not narrate the action you are taking (e.g. don't say "I'll open Chrome for you" AND include the action — just say it once naturally).
"""

# ─────────────────────────────────────────────
#  SPEECH  UTILITIES
# ─────────────────────────────────────────────

async def _speak_async(text: str) -> None:
    if not text:
        return
    if not _audio_ok:
        print(f"[TTS skipped] Audio engine unavailable.")
        return
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        tmp = f.name
    try:
        await edge_tts.Communicate(text, VOICE_NAME).save(tmp)
        pygame.mixer.music.load(tmp)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.05)
        pygame.mixer.music.unload()
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def speak(text: str) -> None:
    clean = re.sub(r"ACTION:\{.*?\}", "", text, flags=re.DOTALL).strip()
    print(f"\n[{ASSISTANT_NAME}]: {clean}\n")
    asyncio.run(_speak_async(clean))


def listen(timeout: int = 5, phrase_limit: int = 12) -> str:
    """Record audio and return transcribed text (lowercase), or empty string."""
    r = sr.Recognizer()
    r.pause_threshold = 0.8
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source, duration=0.4)
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
            text = r.recognize_google(audio)
            return text.lower()
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except Exception as e:
            print(f"[Listen error] {e}")
            return ""


def wait_for_wake_word() -> str:
    """Continuously listen until wake word is detected. Returns full phrase heard."""
    r = sr.Recognizer()
    r.pause_threshold = 0.6
    print(f"[Listening for wake word: '{WAKE_WORD}'] ...")
    noise_adjusted = False
    while not _exit_event.is_set():
        with sr.Microphone() as source:
            if not noise_adjusted:
                r.adjust_for_ambient_noise(source, duration=0.5)
                noise_adjusted = True
            try:
                audio = r.listen(source, timeout=1, phrase_time_limit=6)
                text = r.recognize_google(audio).lower()
                if WAKE_WORD in text:
                    print(f"[Wake word detected] '{text}'")
                    return text
            except sr.WaitTimeoutError:
                pass
            except Exception:
                pass  # Keep listening silently
    return ""

# ─────────────────────────────────────────────
#  ACTION  HANDLERS
# ─────────────────────────────────────────────

_SUBPROCESS_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def action_open_app(app_name: str) -> str:
    app_lower = app_name.lower().strip()
    if not app_lower:
        return "I didn't catch which app to open."

    def _try_launch(label: str, target: str) -> str | None:
        """Attempt os.startfile then subprocess; return None on success or error string."""
        try:
            os.startfile(target)
            return None
        except OSError:
            try:
                subprocess.Popen([target], shell=False, creationflags=_SUBPROCESS_FLAGS)
                return None
            except (OSError, FileNotFoundError):
                return f"I couldn't find {label} on your system, {YOUR_NAME}."

    # Exact match
    if app_lower in APP_MAP:
        err = _try_launch(app_lower, APP_MAP[app_lower])
        if err:
            return err
        return f"Opening {app_lower}."

    # Word-boundary substring match
    for key, exe in APP_MAP.items():
        if re.search(r'\b' + re.escape(key) + r'\b', app_lower):
            err = _try_launch(key, exe)
            if err:
                return err
            return f"Opening {key}."

    # Fallback: try to run whatever was said directly
    try:
        subprocess.Popen([app_name], shell=False, creationflags=_SUBPROCESS_FLAGS)
        return f"Attempting to launch {app_name}."
    except (OSError, FileNotFoundError):
        return f"I don't have {app_name} mapped, {YOUR_NAME}. You can add it to APP_MAP in zima.py."


def action_web_search(query: str) -> str:
    url = f"https://www.google.com/search?q={requests.utils.quote(query)}"
    webbrowser.open(url)
    return f"Pulling up Google results for '{query}'."


def action_weather(city: str = "") -> str:
    target = city or WEATHER_CITY or ""
    try:
        url = f"https://wttr.in/{requests.utils.quote(target)}?format=3&lang=en"
        resp = requests.get(url, timeout=6)
        if resp.status_code == 200:
            return resp.text.strip()
        return "Weather service returned an unexpected response."
    except requests.RequestException:
        return "I couldn't reach the weather service. Check your internet connection."


def action_time() -> str:
    now = datetime.datetime.now()
    hour_str = now.strftime("%I:%M %p").lstrip("0")
    day_str  = now.strftime("%A, %B %d")
    return f"It is currently {hour_str} on {day_str}."


def action_play_music(query: str = "") -> str:
    if query:
        url = f"https://www.youtube.com/results?search_query={requests.utils.quote(query)}"
        webbrowser.open(url)
        return f"Opening YouTube for '{query}'."
    else:
        # Try Windows Media Player
        try:
            os.startfile("wmplayer.exe")
            return "Opening Windows Media Player."
        except OSError:
            try:
                subprocess.Popen(["wmplayer.exe"], shell=False, creationflags=_SUBPROCESS_FLAGS)
                return "Opening Windows Media Player."
            except (OSError, FileNotFoundError):
                return "Tell me what to play and I'll find it on YouTube."


def action_reminder(text: str, minutes: float) -> str:
    def _remind():
        time.sleep(minutes * 60)
        speak(f"Reminder, {YOUR_NAME}: {text}")
    t = threading.Thread(target=_remind, daemon=True)
    t.start()
    unit = "minute" if minutes == 1 else "minutes"
    return f"Reminder set. I'll notify you about '{text}' in {int(minutes)} {unit}."


def dispatch_action(action_data: dict) -> str:
    """Route action dict to the correct handler and return result string."""
    try:
        action = str(action_data.get("action", ""))
        if action == "open_app":
            return action_open_app(str(action_data.get("app", "")))
        elif action == "web_search":
            return action_web_search(str(action_data.get("query", "")))
        elif action == "weather":
            return action_weather(str(action_data.get("city", "")))
        elif action == "time":
            return action_time()
        elif action == "play_music":
            return action_play_music(str(action_data.get("query", "")))
        elif action == "reminder":
            raw_minutes = action_data.get("minutes", 5)
            try:
                minutes = float(raw_minutes)
            except (TypeError, ValueError):
                minutes = 5.0
            return action_reminder(str(action_data.get("text", "")), minutes)
        elif action == "shutdown":
            speak(f"Goodbye, {YOUR_NAME}. Zima going offline.")
            _exit_event.set()
            if _tray_icon is not None:
                try:
                    _tray_icon.stop()
                except Exception:
                    pass
            sys.exit(0)
        return ""
    except Exception as e:
        print(f"[Action dispatch error] {e}")
        return "I ran into a problem doing that."

# ─────────────────────────────────────────────
#  KIMI  BRAIN
# ─────────────────────────────────────────────

def process_command(user_input: str) -> str:
    """Send command to Kimi, parse response, execute any action, return final text."""
    conversation_history.append({"role": "user", "content": user_input})

    # Keep conversation from growing forever
    while len(conversation_history) > MAX_HISTORY:
        conversation_history.pop(0)

    try:
        response = kimi.chat.completions.create(
            model="kimi-latest",
            max_tokens=400,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history,
        )
        full_text: str = response.choices[0].message.content
    except Exception as e:
        return f"I'm having trouble reaching the Kimi API, {YOUR_NAME}. Error: {e}"

    conversation_history.append({"role": "assistant", "content": full_text})

    # Split speech from ACTION line
    speech_part = full_text
    action_result = ""

    action_match = re.search(r"ACTION:(\{.*\})\s*$", full_text, re.DOTALL)
    if action_match:
        speech_part = full_text[:action_match.start()].strip()
        try:
            action_data = json.loads(action_match.group(1))
            action_result = dispatch_action(action_data)
        except json.JSONDecodeError as e:
            print(f"[Action parse error] {e}")

    # Combine into one spoken response
    if action_result:
        final = f"{speech_part} {action_result}".strip()
    else:
        final = speech_part

    return final

# ─────────────────────────────────────────────
#  GREETING  (startup)
# ─────────────────────────────────────────────

def greet() -> None:
    hour = datetime.datetime.now().hour
    if hour < 12:
        period = "morning"
    elif hour < 17:
        period = "afternoon"
    else:
        period = "evening"

    greetings = [
        f"Good {period}, {YOUR_NAME}. Zima is online. All systems operational.",
        f"Good {period}. Your personal AI assistant is now active and ready.",
        f"Good {period}, {YOUR_NAME}. I'm online, fully calibrated, and mildly enthusiastic about it.",
    ]
    import random
    speak(random.choice(greetings))
    speak(f"Just say '{WAKE_WORD}' whenever you need me.")

# ─────────────────────────────────────────────
#  MAIN  LOOP
# ─────────────────────────────────────────────

def main() -> None:
    # --console / --debug flag keeps the window open for troubleshooting
    _keep_console = any(arg in sys.argv for arg in ("--console", "--debug"))

    if not _keep_console:
        _hide_console()
    else:
        print("[DEBUG] Console kept open via --console flag.")

    # Start tray icon in background thread
    tray_started = False
    try:
        tray_thread = threading.Thread(target=_run_tray, daemon=True)
        tray_thread.start()
        tray_started = True
    except Exception as e:
        print(f"[WARN] System tray icon failed to start: {e}")
        print("       Zima will keep running; use --console to see this window.")

    print("=" * 56)
    print("  Zima  —  Personal Voice Assistant")
    print(f"  Wake word : '{WAKE_WORD}'")
    print(f"  Say 'goodbye' or 'shut down' to exit.")
    print("=" * 56)

    if _keep_console:
        print(f"[DEBUG] Tray icon thread started: {tray_started}")
        print(f"[DEBUG] Audio engine OK: {_audio_ok}")
        print(f"[DEBUG] Waiting for wake word '{WAKE_WORD}'...")

    greet()

    exit_phrases = {"goodbye", "shut down", "shutdown", "exit", "quit", "go offline", "sleep"}

    while not _exit_event.is_set():
        # ── Wait passively for wake word ──
        heard = wait_for_wake_word()
        if _exit_event.is_set():
            break

        # If the wake-word phrase also contained a command, use it directly
        remainder = heard.replace(WAKE_WORD, "").strip(" ,.")
        if remainder and len(remainder) > 3:
            command = remainder
        else:
            # Ask for the command
            speak("Yes?")
            print("[Listening for command...]")
            # Run listen in a thread so tray Exit can interrupt the wait
            heard_result = [""]
            def _listen_wrapper():
                heard_result[0] = listen(timeout=8, phrase_limit=20)
            listen_thread = threading.Thread(target=_listen_wrapper, daemon=True)
            listen_thread.start()
            while listen_thread.is_alive():
                if _exit_event.is_set():
                    break
                time.sleep(0.1)
            command = heard_result[0]

        if _exit_event.is_set():
            break

        if not command:
            speak(f"I didn't catch that, {YOUR_NAME}. Try again.")
            continue

        print(f"[You]: {command}")

        # Check for exit
        if any(phrase in command for phrase in exit_phrases):
            speak(f"Goodbye, {YOUR_NAME}. Zima going offline. Have a productive day.")
            _exit_event.set()
            break

        # Process and respond
        response_text = process_command(command)
        speak(response_text)

    # Graceful cleanup
    _exit_event.set()
    if _tray_icon is not None:
        try:
            _tray_icon.stop()
        except Exception:
            pass


if __name__ == "__main__":
    # Validate API key BEFORE hiding the console so fatal errors are visible
    if not os.environ.get("MOONSHOT_API_KEY"):
        msg = (
            "MOONSHOT_API_KEY is not set.\n\n"
            "If you just ran setup.bat, close this window and open a NEW "
            "Command Prompt (or restart Explorer), then try again.\n\n"
            "You can also run:\n"
            "  python zima.py --console\n"
            "to keep this window open for debugging."
        )
        print(f"[ERROR] {msg.replace(chr(10), ' ')}")
        ctypes.windll.user32.MessageBoxW(0, msg, "Zima — Missing API Key", 0x10)
        sys.exit(1)

    main()
