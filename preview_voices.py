"""
preview_voices.py — Audition edge-tts voices and pick one for Zima.

Setup (run once):
    pip install edge-tts pygame

Run:
    python preview_voices.py

Picks are saved to voice_picks.txt in real time — safe to close the window.
"""

import asyncio
import os
import sys
import tempfile
import time

try:
    import edge_tts
except ImportError:
    sys.exit("Missing dependency. Run:  pip install edge-tts")

try:
    import pygame
except ImportError:
    sys.exit("Missing dependency. Run:  pip install pygame")

SAMPLE = (
    "Good evening. Zima is online, fully calibrated. "
    "All systems nominal. How can I assist you?"
)
PICKS_FILE = os.path.join(os.path.dirname(__file__), "voice_picks.txt")
ALL_LOCALES: dict[str, str] = {
    "1": "en-US",  # American
    "2": "en-GB",  # British
    "3": "en-AU",  # Australian
    "4": "en-CA",  # Canadian
    "5": "en-IE",  # Irish
    "6": "en-NZ",  # New Zealand
    "7": "en-IN",  # Indian
}
LOCALE_LABELS: dict[str, str] = {
    "en-US": "American",
    "en-GB": "British",
    "en-AU": "Australian",
    "en-CA": "Canadian",
    "en-IE": "Irish",
    "en-NZ": "New Zealand",
    "en-IN": "Indian",
}

# ─────────────────────────────────────────────────────────────────────────────

async def get_voices(gender_filter: str | None, locale_filter: list[str]) -> list[dict]:
    all_voices = await edge_tts.list_voices()
    voices = [v for v in all_voices if v["Locale"] in locale_filter]
    if gender_filter:
        voices = [v for v in voices if v["Gender"].lower() == gender_filter]
    return voices

async def tts_to_file(text: str, voice: str, path: str) -> None:
    await edge_tts.Communicate(text, voice).save(path)

def play_blocking(path: str) -> None:
    pygame.mixer.music.load(path)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.05)
    pygame.mixer.music.unload()

def save_pick(name: str) -> None:
    with open(PICKS_FILE, "a", encoding="utf-8") as f:
        f.write(name + "\n")

def ask_filters() -> tuple[str | None, list[str], int]:
    print("\n── Gender filter ──────────────────────────────")
    print("  1  Male only")
    print("  2  Female only")
    print("  3  Both")
    g = input("  Choose [1/2/3, default 3]: ").strip()
    gender = {"1": "male", "2": "female"}.get(g)

    print("\n── Accent filter ──────────────────────────────")
    for key, locale in ALL_LOCALES.items():
        print(f"  {key}  {LOCALE_LABELS[locale]} ({locale})")
    print("  (enter nothing for all accents)")
    raw = input("  Choose accents [e.g. 1 2, default all]: ").strip()
    if raw:
        chosen_locales = [ALL_LOCALES[k] for k in raw.split() if k in ALL_LOCALES]
    else:
        chosen_locales = list(ALL_LOCALES.values())

    print("\n── Start from ─────────────────────────────────")
    n = input("  Start from voice # (default 1): ").strip()
    start = int(n) if n.isdigit() and int(n) >= 1 else 1

    return gender, chosen_locales, start

# ─────────────────────────────────────────────────────────────────────────────

async def main() -> None:
    pygame.mixer.init()

    print("╔══════════════════════════════════════════╗")
    print("║       Zima — Voice Preview Tool          ║")
    print("╚══════════════════════════════════════════╝")

    if os.path.exists(PICKS_FILE):
        print(f"\n  Previous picks found in {PICKS_FILE}")

    gender_filter, locale_filter, start_from = ask_filters()

    print("\nFetching voice list...")
    voices = await get_voices(gender_filter, locale_filter)
    print(f"  {len(voices)} voices matched.\n")

    if start_from > len(voices):
        print(f"Start index {start_from} exceeds voice count ({len(voices)}). Starting from 1.")
        start_from = 1

    print("Controls:")
    print("  Enter        → next voice")
    print("  y + Enter    → save this voice to voice_picks.txt and continue")
    print("  r + Enter    → replay current voice")
    print("  q + Enter    → quit")
    print(f"\n  Picks are saved to: {PICKS_FILE}")
    print("─" * 60)

    tmp = tempfile.mktemp(suffix=".mp3")

    try:
        i = start_from - 1
        while i < len(voices):
            v      = voices[i]
            name   = v["ShortName"]
            gender = v["Gender"]
            locale = v["Locale"]

            accent = LOCALE_LABELS.get(locale, locale)
            print(f"\n[{i+1:02}/{len(voices)}]  {name}  ({gender}, {accent})")
            await tts_to_file(SAMPLE, name, tmp)
            play_blocking(tmp)

            user = input("  → ").strip().lower()

            if user == "q":
                break
            elif user == "r":
                continue  # replay — don't advance i
            elif user == "y":
                save_pick(name)
                print(f"  ✓ Saved to {PICKS_FILE}")

            i += 1

    finally:
        pygame.mixer.quit()
        if os.path.exists(tmp):
            os.unlink(tmp)

    print("\n" + "═" * 60)
    if os.path.exists(PICKS_FILE):
        with open(PICKS_FILE, encoding="utf-8") as f:
            picks = [l.strip() for l in f if l.strip()]
        if picks:
            print("All saved picks:")
            for p in picks:
                print(f"  {p}")
            print("\nTell Claude which one you want and it will update zima.py.")
    else:
        print("No picks saved yet.")

asyncio.run(main())
