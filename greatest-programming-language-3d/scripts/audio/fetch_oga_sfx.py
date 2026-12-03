"""Download verified CC0 1.0 Public Domain SFX packs from OpenGameArt.org and update CREDITS.md."""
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

OGA_CC0_PACKS = [
    ("100 CC0 SFX (Impacts, Explosions, Mechanical, UI)", "rubberduck", "https://opengameart.org/content/100-cc0-sfx", "oga_100_cc0_sfx"),
    ("100 CC0 SFX #2 (Sci-Fi, Hits, Alarms, Whooshes)", "rubberduck", "https://opengameart.org/content/100-cc0-sfx-2", "oga_100_cc0_sfx_2"),
    ("100 CC0 Metal & Wood SFX (Armor, Gates, Footsteps)", "rubberduck", "https://opengameart.org/content/100-cc0-metal-and-wood-sfx", "oga_metal_wood"),
    ("Sci-Fi Effects (Lasers, Portals, Shields, Energy)", "Kenney / OGA CC0", "https://opengameart.org/content/63-digital-sound-effects-lasers-phasers-space-etc", "oga_digital_scifi"),
]


def fetch_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", errors="ignore")


def download_bytes(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest["sfx"] = []

    for name, creator, page_url, subdir in OGA_CC0_PACKS:
        print(f"Checking {name} ({page_url})...")
        try:
            html = fetch_text(page_url)
            # Confirm CC0 license is explicitly listed on page
            if "CC0" not in html and "publicdomain/zero" not in html.lower():
                print(f"  SKIP: CC0 not verified on {page_url}")
                continue
            # Find direct file links on opengameart.org/sites/default/files/
            links = re.findall(r'https://opengameart\.org/sites/default/files/[^\s"\'<>]+', html)
            dl_links = [u for u in links if u.lower().endswith((".zip", ".7z", ".tar.gz", ".ogg", ".wav", ".mp3"))]
            if not dl_links:
                print(f"  No direct archive/audio links found")
                continue
            # Prefer .zip
            zips = [u for u in dl_links if u.lower().endswith(".zip")]
            chosen = zips[0] if zips else dl_links[0]
            print(f"  Verified CC0! Downloading {chosen}")
            data = download_bytes(chosen)
            out_dir = ORIG_SFX / subdir
            out_dir.mkdir(parents=True, exist_ok=True)
            if chosen.lower().endswith(".zip"):
                zp = ORIG_SFX / f"{subdir}.zip"
                zp.write_bytes(data)
                with zipfile.ZipFile(zp, "r") as zf:
                    zf.extractall(out_dir)
            else:
                fname = chosen.split("/")[-1]
                (out_dir / fname).write_bytes(data)

            audio_files = list(out_dir.rglob("*.ogg")) + list(out_dir.rglob("*.wav")) + list(out_dir.rglob("*.mp3")) + list(out_dir.rglob("*.flac"))
            print(f"  OK: {len(audio_files)} CC0 SFX files ready")
            manifest["sfx"].append({
                "name": name,
                "creator": f"{creator} (opengameart.org)",
                "license": "CC0 1.0 Universal (Public Domain)",
                "commercial": "Yes",
                "attribution": "Not required (credited voluntarily)",
                "modifications": "Permitted",
                "source_page": page_url,
                "url": chosen,
                "file_count": len(audio_files),
                "local_dir": str(out_dir),
            })
        except Exception as e:
            print(f"  Error: {e}")

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    lines = [
        "# CREDITS & AUDIO LICENSING",
        "",
        "All third-party background music and sound effect assets used in *The Greatest Programming Language of All Time* have been verified for **commercial and YouTube-safe usage** (CC0 1.0 Public Domain or CC BY 4.0 with full attribution below). Original untouched downloaded files are archived in `assets/audio_originals/`.",
        "",
        "## Background Music (CC BY 4.0 — Commercial Safe)",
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
        "## Sound Effects (CC0 1.0 Public Domain — Commercial Safe)",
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
    print(f"\nCOMPLETE: {len(manifest['music'])} music tracks + {total_sfx} verified CC0 SFX files!")


if __name__ == "__main__":
    main()
