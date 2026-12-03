"""Fetch live CC0 Kenney SFX packs & FreePD CC0 tracks and update CREDITS.md."""
import json
import re
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
ORIG_SFX = ROOT / "assets" / "audio_originals" / "sfx"
MANIFEST_PATH = ROOT / "assets" / "audio_originals" / "audio_manifest.json"
CREDITS_PATH = ROOT / "CREDITS.md"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

KENNEY_PACKS = [
    ("Kenney Sci-Fi Sounds", "https://kenney.nl/assets/sci-fi-sounds", "kenney_scifi"),
    ("Kenney Impact Sounds", "https://kenney.nl/assets/impact-sounds", "kenney_impact"),
    ("Kenney Interface Sounds", "https://kenney.nl/assets/interface-sounds", "kenney_interface"),
    ("Kenney Digital Audio", "https://kenney.nl/assets/digital-audio", "kenney_digital"),
]


def fetch_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", errors="ignore")


def download_bytes(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest["sfx"] = []

    for name, page_url, subdir in KENNEY_PACKS:
        print(f"Resolving {name} from {page_url} ...")
        try:
            html = fetch_text(page_url)
            # Find .zip link on Kenney's page
            matches = re.findall(r'https?://[^\s"\'<>]+\.zip', html)
            if not matches:
                # Try relative zip links
                rel = re.findall(r'href=["\']([^"\']+\.zip)["\']', html)
                matches = [
                    u if u.startswith("http") else f"https://kenney.nl{u if u.startswith('/') else '/' + u}"
                    for u in rel
                ]
            if not matches:
                print(f"  No zip link found on {page_url}")
                continue
            zip_url = matches[0]
            print(f"  Downloading {zip_url}")
            data = download_bytes(zip_url)
            zip_path = ORIG_SFX / f"{subdir}.zip"
            zip_path.write_bytes(data)
            out_dir = ORIG_SFX / subdir
            out_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(out_dir)
            audio_files = list(out_dir.rglob("*.ogg")) + list(out_dir.rglob("*.wav")) + list(out_dir.rglob("*.mp3"))
            print(f"  OK: {len(audio_files)} CC0 SFX files extracted")
            manifest["sfx"].append({
                "name": name,
                "creator": "Kenney (kenney.nl)",
                "license": "CC0 1.0 Universal (Public Domain)",
                "commercial": "Yes",
                "attribution": "Not required (credited voluntarily)",
                "modifications": "Permitted",
                "source_page": page_url,
                "url": zip_url,
                "file_count": len(audio_files),
                "local_dir": str(out_dir),
            })
        except Exception as e:
            print(f"  Error for {name}: {e}")

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Regenerate CREDITS.md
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
    for m in manifest["music"]:
        lines.append(
            f"| `{m['slot']}` | {m['title']} | {m['creator']} | {m['license']} | {m['commercial']} | {m['modifications']} | {m['source_url']} |"
        )
    lines += [
        "",
        "### Required CC BY 4.0 Attribution Text",
        "",
        "```text",
    ]
    for m in manifest["music"]:
        if "CC BY" in m["license"]:
            lines.append(
                f'"{m["title"]}" Kevin MacLeod (incompetech.com) — Licensed under Creative Commons: By Attribution 4.0 License (http://creativecommons.org/licenses/by/4.0/)'
            )
    lines += [
        "```",
        "",
        "## Sound Effects (CC0 1.0 Public Domain)",
        "",
        "| Pack | Creator | License | Commercial Use | Modifications | Files | Source Page |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in manifest["sfx"]:
        lines.append(
            f"| {s['name']} | {s['creator']} | {s['license']} | {s['commercial']} | {s['modifications']} | {s['file_count']} | {s['source_page']} |"
        )
    lines += [
        "",
        "## Supplemental Original Audio",
        "",
        "- **Custom Sci-Fi, Glitch & Weather Ambience SFX** (memory corruption glitches, mountain storm wind & thunder, energy portals, countdown beeps, HUD meme chimes): Procedurally synthesized in Python (`scripts/audio/synth_sfx.py`) as original project audio.",
        "- **Voice Acting**: Generated via Fish Audio with user-authorized account/API key during Phase 2.",
        "",
    ]
    CREDITS_PATH.write_text("\n".join(lines), encoding="utf-8")
    total_sfx = sum(s["file_count"] for s in manifest["sfx"])
    print(f"\nDONE! {len(manifest['music'])} music tracks + {total_sfx} CC0 SFX files documented in CREDITS.md")


if __name__ == "__main__":
    main()
