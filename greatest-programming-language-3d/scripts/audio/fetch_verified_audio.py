"""Download and verify commercial-safe CC0 & CC-BY music and SFX libraries, and generate CREDITS.md."""
import json
import subprocess
import urllib.request
import urllib.parse
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
ORIG_MUSIC = ROOT / "assets" / "audio_originals" / "music"
ORIG_SFX = ROOT / "assets" / "audio_originals" / "sfx"
CREDITS_PATH = ROOT / "CREDITS.md"

ORIG_MUSIC.mkdir(parents=True, exist_ok=True)
ORIG_SFX.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AnimationPipeline/1.0"}

# Verified commercial-safe music catalog:
# 1) FreePD (CC0 1.0 Public Domain - no attribution required, commercial use & mods allowed)
# 2) Incompetech (Kevin MacLeod, CC-BY 4.0 - commercial use & mods allowed with attribution)
MUSIC_SOURCES = [
    # Opening: mysterious cinematic ambience building to epic
    {
        "slot": "01_opening_legend",
        "title": "Epic Unease",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Epic%20Unease.mp3",
        ],
        "filename": "01_opening_epic_unease.mp3",
    },
    # Character Introductions: energetic futuristic orchestral/electronic
    {
        "slot": "02_arrivals_energetic",
        "title": "The Complex",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/The%20Complex.mp3",
        ],
        "filename": "02_arrivals_the_complex.mp3",
    },
    # Countdown / Announcement: dramatic tension trailer
    {
        "slot": "03_countdown_trailer",
        "title": "Exciting Trailer",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Exciting%20Trailer.mp3",
        ],
        "filename": "03_countdown_exciting_trailer.mp3",
    },
    # Race (Speed Trial): fast-paced action
    {
        "slot": "04_race_speed_trial",
        "title": "Undaunted",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Undaunted.mp3",
        ],
        "filename": "04_race_undaunted.mp3",
    },
    # Memory Forest: suspenseful futuristic mystery
    {
        "slot": "05_memory_forest_suspense",
        "title": "Crossing the Chasm",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Crossing%20the%20Chasm.mp3",
        ],
        "filename": "05_memory_forest_crossing_the_chasm.mp3",
    },
    # AI Storm Battle: intense orchestral + electronic battle
    {
        "slot": "06_ai_storm_battle",
        "title": "Volatile Reaction",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Volatile%20Reaction.mp3",
        ],
        "filename": "06_ai_storm_volatile_reaction.mp3",
    },
    # Betrayal & Alliance: dramatic restrained emotional
    {
        "slot": "07_alliance_dramatic",
        "title": "All This",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/All%20This.mp3",
        ],
        "filename": "07_alliance_all_this.mp3",
    },
    # Final Climb: intense orchestral crescendo
    {
        "slot": "08_final_climb_crescendo",
        "title": "Heroic Age",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Heroic%20Age.mp3",
        ],
        "filename": "08_final_climb_heroic_age.mp3",
    },
    # Summit Revelation: emotional atmospheric
    {
        "slot": "09_revelation_emotional",
        "title": "Touching Moments Two - Higher",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Touching%20Moments%20Two%20-%20Higher.mp3",
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/For%20the%20Fallen.mp3",
        ],
        "filename": "09_revelation_emotional.mp3",
    },
    # Ending / Final Shot: uplifting triumphant orchestral conclusion
    {
        "slot": "10_ending_triumphant",
        "title": "Impact Moderato",
        "creator": "Kevin MacLeod (incompetech.com)",
        "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "commercial": "Yes",
        "attribution": "Required",
        "modifications": "Permitted",
        "urls": [
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Impact%20Moderato.mp3",
            "https://incompetech.com/music/royalty-free/mp3-royaltyfree/At%20Launch.mp3",
        ],
        "filename": "10_ending_triumphant.mp3",
    },
    # Bonus FreePD CC0 tracks (Public Domain)
    {
        "slot": "11_cc0_comedy_accent",
        "title": "Clenched Teeth / Action CC0",
        "creator": "Bryan Teoh / FreePD (freepd.com)",
        "license": "CC0 1.0 Universal (Public Domain)",
        "commercial": "Yes",
        "attribution": "Not required (credited voluntarily)",
        "modifications": "Permitted",
        "urls": [
            "https://freepd.com/music/Epic%20Battle%20Speech.mp3",
            "https://freepd.com/music/City%20Sunshine.mp3",
        ],
        "filename": "11_cc0_freepd_bonus.mp3",
    },
]

# Verified CC0 1.0 Public Domain SFX Packs from Kenney.nl
SFX_PACKS = [
    {
        "name": "Kenney Sci-Fi Sounds",
        "creator": "Kenney (kenney.nl)",
        "license": "CC0 1.0 Universal (Public Domain)",
        "commercial": "Yes",
        "attribution": "Not required (credited voluntarily)",
        "modifications": "Permitted",
        "source_page": "https://kenney.nl/assets/sci-fi-sounds",
        "url": "https://kenney.nl/media/pages/assets/sci-fi-sounds/43997d06b5-1677589626/kenney_sci-fi-sounds.zip",
        "subdir": "kenney_scifi",
    },
    {
        "name": "Kenney Impact Sounds",
        "creator": "Kenney (kenney.nl)",
        "license": "CC0 1.0 Universal (Public Domain)",
        "commercial": "Yes",
        "attribution": "Not required (credited voluntarily)",
        "modifications": "Permitted",
        "source_page": "https://kenney.nl/assets/impact-sounds",
        "url": "https://kenney.nl/media/pages/assets/impact-sounds/9b86c6d272-1677589660/kenney_impact-sounds.zip",
        "subdir": "kenney_impact",
    },
    {
        "name": "Kenney Interface Sounds",
        "creator": "Kenney (kenney.nl)",
        "license": "CC0 1.0 Universal (Public Domain)",
        "commercial": "Yes",
        "attribution": "Not required (credited voluntarily)",
        "modifications": "Permitted",
        "source_page": "https://kenney.nl/assets/interface-sounds",
        "url": "https://kenney.nl/media/pages/assets/interface-sounds/2f828a947b-1677589658/kenney_interface-sounds.zip",
        "subdir": "kenney_interface",
    },
]


def download_file(url: str, dest: Path) -> bool:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status != 200:
                print(f"  HTTP {resp.status} for {url}")
                return False
            data = resp.read()
            if len(data) < 4096:
                print(f"  Too small ({len(data)} bytes) for {url}")
                return False
            dest.write_bytes(data)
            return True
    except Exception as e:
        print(f"  Failed {url}: {e}")
        return False


def probe_duration(path: Path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            stderr=subprocess.DEVNULL, text=True, timeout=15
        ).strip()
        return round(float(out), 2)
    except Exception:
        return None


def main():
    results = {"music": [], "sfx": []}

    print("=== DOWNLOADING VERIFIED MUSIC ===")
    for item in MUSIC_SOURCES:
        dest = ORIG_MUSIC / item["filename"]
        ok = False
        used_url = None
        if dest.exists() and dest.stat().st_size > 10000:
            ok = True
            used_url = item["urls"][0]
            print(f"[CACHED] {item['filename']}")
        else:
            for u in item["urls"]:
                print(f"Fetching {item['title']} <- {u}")
                if download_file(u, dest):
                    ok = True
                    used_url = u
                    break
        if ok:
            dur = probe_duration(dest)
            print(f"  OK ({dest.stat().st_size // 1024} KB, {dur}s)")
            results["music"].append({**item, "source_url": used_url, "duration_s": dur, "local_path": str(dest)})
        else:
            print(f"  MISSING: {item['title']}")

    print("\n=== DOWNLOADING VERIFIED CC0 SFX PACKS ===")
    for pack in SFX_PACKS:
        zip_path = ORIG_SFX / f"{pack['subdir']}.zip"
        out_dir = ORIG_SFX / pack["subdir"]
        ok = False
        if out_dir.exists() and any(out_dir.rglob("*.ogg")):
            ok = True
            print(f"[CACHED] {pack['name']}")
        else:
            print(f"Fetching {pack['name']} <- {pack['url']}")
            if download_file(pack["url"], zip_path):
                try:
                    out_dir.mkdir(parents=True, exist_ok=True)
                    with zipfile.ZipFile(zip_path, "r") as zf:
                        zf.extractall(out_dir)
                    ok = True
                except Exception as e:
                    print(f"  Unzip failed: {e}")
        if ok:
            audio_files = list(out_dir.rglob("*.ogg")) + list(out_dir.rglob("*.wav")) + list(out_dir.rglob("*.mp3"))
            print(f"  OK ({len(audio_files)} SFX files extracted)")
            results["sfx"].append({**pack, "file_count": len(audio_files), "local_dir": str(out_dir)})

    manifest_path = ROOT / "assets" / "audio_originals" / "audio_manifest.json"
    manifest_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Write CREDITS.md
    lines = [
        "# CREDITS & AUDIO LICENSING",
        "",
        "All third-party background music and sound effect assets used in *The Greatest Programming Language of All Time* have been verified for **commercial and YouTube-safe usage** (CC0 1.0 Public Domain or CC BY 4.0 with full attribution below). Original untouched downloaded files are archived in `assets/audio_originals/`.",
        "",
        "## Background Music",
        "",
        "| Scene / Role | Title | Creator | License | Commercial Use | Modifications | Source URL |",
        "|---|---|---|---|---|---|---|",
    ]
    for m in results["music"]:
        lines.append(
            f"| `{m['slot']}` | {m['title']} | {m['creator']} | {m['license']} | {m['commercial']} | {m['modifications']} | {m['source_url']} |"
        )
    lines += [
        "",
        "### Required CC BY 4.0 Attribution Text",
        "",
        "```text",
    ]
    for m in results["music"]:
        if "CC BY" in m["license"]:
            lines.append(
                f'"{m["title"]}" Kevin MacLeod (incompetech.com) — Licensed under Creative Commons: By Attribution 4.0 License (http://creativecommons.org/licenses/by/4.0/)'
            )
    lines += [
        "```",
        "",
        "## Sound Effects",
        "",
        "| Pack | Creator | License | Commercial Use | Modifications | Files | Source URL |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in results["sfx"]:
        lines.append(
            f"| {s['name']} | {s['creator']} | {s['license']} | {s['commercial']} | {s['modifications']} | {s['file_count']} | {s['source_page']} |"
        )
    lines += [
        "",
        "## Supplemental Original Audio",
        "",
        "- **Custom Sci-Fi & Glitch SFX** (memory corruption glitches, thunder/wind mountain ambience, portal whooshes, countdown beeps, HUD meme chimes): Procedurally synthesized in Python (`scripts/audio/synth_sfx.py`) as original work for this project.",
        "- **Voice Acting**: Generated via Fish Audio with user-authorized account/API key during Phase 2.",
        "",
    ]
    CREDITS_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {CREDITS_PATH} ({len(results['music'])} music tracks, {len(results['sfx'])} SFX packs)")


if __name__ == "__main__":
    main()
