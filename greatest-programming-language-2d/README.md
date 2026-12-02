# THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME (2D Animated Short)

A **5–6 minute (`05:45` main story / `06:03` with credits & post-credit)** 2D stickfigure action-comedy animated film crafted in the spirit of **Alan Becker** and **Hyun's Dojo**, rendered purely in 2D (`1920x1080 @ 30 FPS`) using **SVG + Pygame-CE / Cairo / NumPy / OpenCV + FFmpeg H.264**.

---

## Cast

1. **Python** (`#3776AB` / `#FFD43B`) — Utility belt, AI helper drones, holographic code
2. **C++** (`#00599C` / `#659AD2`) — Muscular stickfigure build, energy armor, heavy mechanical gauntlets
3. **JavaScript** (`#F7DF1E` / `#FF8C00`) — Electric limb arcs, expressive chaotic face, glitch clones & portals
4. **Java** (`#D32F2F` / `#E76F00`) — Knightly stance, chest energy core, digital sword
5. **C#** (`#68217A` / `#9B4F96`) — Holographic gauntlet, elegant energy blade, tactical poise
6. **Rust** (`#CE422B` / `#374151`) — Reinforced frame, massive hexagonal energy shield
7. **C** (`#2E8B57` / `#00C853`) — Elder posture & brow details, ancient mechanical staff
8. **Go** (`#00ADD8` / `#5DC9E2`) — Streamlined silhouette, cyan propulsion boots
9. **Assembly** *(Post-Credit)* (`#0B0D12` / `#F59E0B`) — Mysterious black stickfigure with `ASSEMBLY` emblem

Plus **Narrator** (deep cinematic) and **Announcer** (booming robotic arena PA).

---

## Project Structure

```text
greatest-programming-language-2d/
├── docs/
│   ├── screenplay.md          # Complete 11-scene + credits + post-credit script
│   ├── storyboard.md          # Shot-by-shot framing, camera, VFX & timing spec
│   └── voice_manifest.json    # 45-line timed voiceover & HUD callout manifest
├── assets/
│   ├── svg/                   # Emblems, weapons/gear, and world/UI props
│   ├── audio_originals/       # Verified CC0 / CC-BY music & SFX source packs
│   └── preview_assets.html    # Interactive SVG asset browser
├── engine/                    # Pure 2D stickman animation, VFX, camera, HUD & renderer
├── audio/                     # Synthesized voiceovers, lipsync.json, SFX, scene mixes
├── scenes/                    # Per-scene animation scripts (scene_01 .. post_credit)
├── scripts/                   # Build, audio mixing, showcase & assembly scripts
├── renders/                   # Previews, per-scene MP4s, and final composite video
├── exports/                   # Final film export & SRT subtitles
├── CREDITS.md                 # CC0 / CC-BY audio & asset attributions
└── README.md                  # This overview
```

---

## Pre-Production Documents

- [Screenplay](docs/screenplay.md) — Full dialogue, action comedy beats, and character cues across all 11 scenes, credits, and post-credit.
- [Storyboard](docs/storyboard.md) — Exact frame ranges (`10,350` main frames + `540` credits/post-credit frames), camera zoom/trauma, slow-mo/impact frames, and asset mappings.
- [Voice Manifest](docs/voice_manifest.json) — Machine-readable manifest (`45` non-overlapping lines) with global `start_s`, `scene_offset_s`, `max_duration_s`, `role`, `voice_direction`, and `hud_callout` payloads for TTS synthesis, lip-sync, subtitles, and HUD speech bubbles.
