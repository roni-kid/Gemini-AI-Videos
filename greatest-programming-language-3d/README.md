# THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME
### A Cinematic 3D Animated Short Film

A 5:45 (8,280-frame) comedy-action 3D animated short film produced in **Blender 5.3 (Cycles CUDA GPU, 1920×1080, 24fps)**, **Fish Audio (`s2.1-pro-free`)**, and **FFmpeg**, following eight iconic programming languages (**Python, C++, JavaScript, Java, C#, Rust, C, Go**) — plus cameos from **TypeScript**, **HTML**, and **Assembly** — racing up **Mount Algorithm** in *The Realm of Code*.

---

## Final Deliverables

- **Final Animated Film:** `exports/The_Greatest_Programming_Language.mp4` *(1920×1080, 24 fps, 05:45.00, 8,280 frames, H.264 6.4 Mbps + 48 kHz stereo AAC)*
- **Toggleable Subtitles:** `exports/The_Greatest_Programming_Language.srt`
- **Editable Blender Scene Files:** `scenes/scene_01.blend` – `scenes/scene_11.blend`
- **Editable Character Rigs (11 total):** `assets/characters/*.blend` *(23 bones, 7 lip-sync shape keys each)*
- **Character Reference & Turnaround Sheets:** `assets/characters/turnarounds/` *(8-hero lineup, cameo lineup, and 8 individual 3-angle studio sheets)*
- **Editable Environment Sets (7 total):** `assets/environments/*.blend`
- **Screenplay, Storyboard & Visual Style Guide:** `docs/screenplay.md`, `docs/storyboard.md`, `docs/visual_style_guide.md`, `docs/voice_casting_manifest.json`
- **Audio Credits & Original Licensed Audio:** `CREDITS.md` + `assets/audio_originals/` *(10 verified CC-BY 4.0 music tracks + 362 CC0 SFX)*

---

## Environment & Dependencies

- **Blender 5.3.0** (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`)
- **NVIDIA RTX 5060 Laptop GPU** (Cycles CUDA GPU Compute + OpenImageDenoise GPU)
- **Python 3.14** (`numpy`, `scipy`, `pillow`, `pydub`, `soundfile`)
- **FFmpeg / FFprobe** on `PATH`
- **Fish Audio API key** stored in `.env` (`FISH_API_KEY=...`, ignored by `.gitignore`)

---

## Reproducible Production Pipeline

```powershell
# 1. Download verified commercial-safe music (CC-BY 4.0) & SFX (CC0 1.0)
python scripts/audio/fetch_verified_audio.py
python scripts/audio/fetch_oga_sfx.py
python scripts/audio/synth_sfx.py

# 2. Build & verify all 11 rigged Blender character assets + render turnarounds
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python scripts/characters/build_all_characters.py
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python scripts/characters/verify_rigs.py
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python scripts/characters/render_turnarounds.py
python scripts/characters/compose_sheets.py

# 3. Build all 7 modular 3D environments
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python scripts/environments/build_all_environments.py

# 4. Synthesize 45 Fish Audio voice lines, extract lip-sync curves & mix 5:45 master audio
python scripts/audio/generate_voices_fish.py
python scripts/audio/lipsync_analyzer.py
python scripts/audio/mix_audio.py

# 5. Assemble & animate all 11 scenes with lip-sync (.blend)
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python scripts/scenes/build_all_scenes.py

# 6. Render on Cycles CUDA GPU & export final film + .srt subtitles (resumable per scene/frame)
python scripts/pipeline/render_film.py --mode preview_stills
python scripts/pipeline/render_film.py --mode preview_animatic
python scripts/pipeline/render_film.py --mode final
```
