"""Full 2D film audio mixing pipeline: music bed (smooth ducking), SFX cues, voiceovers, per-scene WAVs, master WAV & SRT."""
import json
import math
from pathlib import Path
from pydub import AudioSegment

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language-2d")
MANIFEST_PATH = ROOT / "docs" / "voice_manifest.json"
CUES_PATH = ROOT / "docs" / "audio_cues.json"
ORIG_MUSIC = ROOT / "assets" / "audio_originals" / "music"
SFX_DIR = ROOT / "audio" / "sfx"
VO_DIR = ROOT / "audio" / "voiceovers"
SCENE_AUDIO_DIR = ROOT / "audio" / "scenes"
OUT_MIX = ROOT / "audio" / "master_mix.wav"
OUT_SRT = ROOT / "exports" / "The_Greatest_Programming_Language.srt"

SR = 48000

# Exact scene ranges matching docs/storyboard.md (total 363.0s @ 30fps)
SCENE_RANGES = [
    ("scene_01",    0.0,   30.0),
    ("scene_02",    30.0,  75.0),
    ("scene_03",    75.0,  95.0),
    ("scene_04",    95.0,  125.0),
    ("scene_05",    125.0, 160.0),
    ("scene_06",    160.0, 190.0),
    ("scene_07",    190.0, 225.0),
    ("scene_08",    225.0, 270.0),
    ("scene_09",    270.0, 300.0),
    ("scene_10",    300.0, 330.0),
    ("scene_11",    330.0, 345.0),
    ("credits",     345.0, 355.0),
    ("post_credit", 355.0, 363.0),
]

# Music timeline across all 11 scenes + credits tail (post_credit drops to tense silence + sub-bass)
MUSIC_TIMELINE = [
    ("01_opening_epic_unease.mp3",              0.0,   31.0,  0.30, 1200, 1400),
    ("02_arrivals_the_complex.mp3",             30.0,  76.0,  0.25, 1000, 1400),
    ("03_countdown_exciting_trailer.mp3",       75.0,  96.0,  0.34, 900,  1200),
    ("04_race_undaunted.mp3",                   95.0,  126.0, 0.29, 900,  1400),
    ("05_memory_forest_crossing_the_chasm.mp3", 125.0, 161.0, 0.27, 1000, 1400),
    ("06_ai_storm_volatile_reaction.mp3",       160.0, 191.0, 0.33, 800,  1400),
    ("07_alliance_all_this.mp3",                190.0, 226.0, 0.29, 1000, 1400),
    ("08_final_climb_heroic_age.mp3",           225.0, 271.0, 0.36, 1000, 1600),
    ("09_revelation_emotional.mp3",             270.0, 330.5, 0.30, 1400, 1600),
    ("10_ending_triumphant.mp3",                329.0, 355.0, 0.36, 1200, 3200),
]

# Storyboard-synced SFX cues: (filename, global_time_s, gain_db)
DEFAULT_SFX_CUES = [
    # Scene 1: Prologue
    ("mountain_wind_loop.wav",     0.5,  -16.0),
    ("thunder_crack.wav",         15.5,   -5.0),
    ("shockwave_boom.wav",        24.0,   -4.0),  # Title card slam
    # Scene 2: The Challengers Arrive (30.0 - 75.0)
    ("shockwave_boom.wav",        30.3,   -2.5),  # C++ meteor slam
    ("cc0_metal_clang.wav",       32.0,   -4.0),  # Gauntlets snap
    ("portal_whoosh.wav",         35.8,   -2.0),  # Python portal
    ("hud_pop.wav",               37.0,   -5.0),  # Python wrist hologram
    ("energy_sword_slash.wav",    40.8,   -3.0),  # Java fiery drop + sword plant
    ("cc0_explosion.wav",         45.3,   -3.0),  # JS explosion
    ("electric_arc.wav",          45.7,   -2.5),  # JS glitch clones
    ("stickman_dash_whoosh.wav",  50.2,   -2.0),  # Go cyan propulsion
    ("cc0_phaser_portal.wav",     54.7,   -3.5),  # C# holo platform
    ("borrow_checker_shield.wav", 59.8,   -2.5),  # Rust shield slam
    ("cc0_metal_clang.wav",       60.2,   -3.0),
    ("cc0_bell_gong.wav",         63.5,   -5.0),  # C ancient rune circle
    ("stickman_whoosh.wav",       69.2,   -4.0),  # Go sprint crouch
    # Scene 3: The Race Begins (75.0 - 95.0)
    ("hud_pop.wav",               75.2,   -3.0),  # Scoreboard online
    ("cc0_metal_gate_open.wav",   85.2,   -2.5),  # Gate unlocks
    ("countdown_321.wav",         88.0,   -1.0),  # 3
    ("countdown_321.wav",         89.1,   -1.0),  # 2
    ("countdown_321.wav",         90.2,   -1.0),  # 1
    ("countdown_execute.wav",     91.3,    0.0),  # EXECUTE!
    ("shockwave_boom.wav",        92.2,   -1.5),  # 8-way sonic launch
    # Scene 4: Speed Trial (95.0 - 125.0)
    ("stickman_dash_whoosh.wav",  95.4,   -3.0),  # Go sprint
    ("cc0_wood_break.wav",        97.2,   -4.0),  # Collapsing tiles
    ("stickman_heavy_impact.wav", 99.8,   -1.0),  # C++ punches pendulum
    ("hud_pop.wav",               104.0,  -4.0),  # Python trajectory HUD
    ("cc0_powerup.wav",           105.0,  -4.0),  # Python sky-bridge
    ("cc0_explosion.wav",         109.6,  -2.5),  # JS triggers red trap
    ("portal_whoosh.wav",         111.4,  -3.5),  # JS accidental portal
    ("cc0_spring_boing.wav",      112.5,  -4.5),  # JS bounce off hammer
    ("stickman_whoosh.wav",       117.5,  -4.0),  # C vaults moving bridge
    # Scene 5: Memory Forest (125.0 - 160.0)
    ("stickman_whoosh.wav",       127.0,  -5.0),
    ("segfault_glitch.wav",       136.2,  -1.0),  # C++ corruption trap
    ("borrow_checker_shield.wav", 142.0,  -1.0),  # Rust shield deflects wave
    ("stickman_heavy_impact.wav", 142.1,  -2.5),
    ("thunder_crack.wav",         156.5,  -6.0),  # Distant storm clouds
    # Scene 6: AI Storm (160.0 - 190.0)
    ("thunder_crack.wav",         160.2,  -2.0),  # Sky splits
    ("cc0_laser_01.wav",          163.2,  -5.0),
    ("stickman_punch.wav",        163.8,  -2.5),  # C++ rapid punches
    ("cc0_explosion.wav",         164.4,  -4.0),
    ("energy_sword_slash.wav",    165.4,  -3.0),  # C# & Java blade
    ("cc0_laser_05.wav",          166.5,  -5.0),
    ("cc0_powerup.wav",           167.3,  -4.0),  # Python deploys drones
    ("electric_arc.wav",          173.2,  -2.5),  # JS hacks drones
    ("cc0_zap.wav",               174.0,  -4.0),
    ("shockwave_boom.wav",        180.0,  -2.0),  # Synchronized battle climax
    ("cc0_explosion.wav",         183.5,  -3.0),
    # Scene 7: Betrayal & Alliance (190.0 - 225.0)
    ("energy_sword_slash.wav",    193.0,  -4.0),  # Java parries Go
    ("cc0_wood_break.wav",        196.5,  -3.0),  # JS bridge collapses
    ("cc0_slam_01.wav",           199.5,  -3.0),  # Rust catches JS
    ("cc0_powerup.wav",           215.0,  -2.5),  # 8-color energy surge
    ("cc0_metal_gate_open.wav",   218.5,  -1.5),  # Massive gate blasts open
    ("shockwave_boom.wav",        219.0,  -2.0),
    # Scene 8: Final Climb (225.0 - 270.0)
    ("mountain_wind_loop.wav",    226.0, -14.0),
    ("stickman_dash_whoosh.wav",  228.5,  -4.0),  # Go wall sprint
    ("stickman_heavy_impact.wav", 231.0,  -3.0),  # C++ shatters boulder
    ("thunder_crack.wav",         238.5,  -1.0),  # Giant lightning strike
    ("borrow_checker_shield.wav", 239.0,  -1.5),  # Rust blocks lightning
    ("energy_sword_slash.wav",    241.5,  -3.5),  # Java slashes shrapnel
    ("thunder_crack.wav",         254.0,  -3.5),  # Slow-mo storm backdrop
    ("shockwave_boom.wav",        263.5,  -3.0),  # Summit landing impact
    # Scene 9: The Summit (270.0 - 300.0)
    ("crown_chime.wav",           271.0,  -5.0),
    ("cc0_powerup.wav",           296.0,  -4.0),  # 8 resonance beams
    # Scene 10: The Revelation (300.0 - 330.0)
    ("hud_pop.wav",               301.0,  -5.0),  # Sky inscription
    ("crown_chime.wav",           325.0,  -3.0),  # Symbol of collaboration
    # Scene 11: Finale (330.0 - 345.0)
    ("crown_chime.wav",           341.0,  -4.0),
    # Post-Credit: Assembly (355.0 - 363.0)
    ("cc0_footstep_01.wav",       355.8,  -5.0),
    ("cc0_footstep_01.wav",       356.7,  -4.5),
    ("cc0_footstep_01.wav",       357.6,  -4.0),
    ("shockwave_boom.wav",        360.7,  -4.0),  # Hard cut to black sub-bass sting
]


def _normalize_role(raw_role: str) -> str:
    aliases = {
        "c": "c_lang", "c_lang": "c_lang",
        "go": "go_lang", "go_lang": "go_lang",
        "c++": "cpp", "cpp": "cpp",
        "c#": "csharp", "csharp": "csharp",
        "js": "javascript", "javascript": "javascript",
        "py": "python", "python": "python",
        "java": "java", "rust": "rust",
        "assembly": "assembly", "asm": "assembly",
        "narrator": "narrator", "announcer": "announcer",
    }
    key = (raw_role or "python").strip().lower().replace(" ", "_")
    return aliases.get(key, key)


def _display_speaker(raw_role: str) -> str:
    norm = _normalize_role(raw_role)
    labels = {
        "narrator": "NARRATOR",
        "announcer": "ANNOUNCER",
        "python": "PYTHON",
        "cpp": "C++",
        "javascript": "JAVASCRIPT",
        "java": "JAVA",
        "csharp": "C#",
        "rust": "RUST",
        "c_lang": "C",
        "go_lang": "GO",
        "assembly": "ASSEMBLY",
    }
    return labels.get(norm, norm.upper())


def _find_vo_wav(line: dict) -> Path | None:
    lid = str(line.get("line_id") or line.get("id"))
    role = _normalize_role(line.get("role") or line.get("character") or line.get("speaker") or "python")
    candidates = []
    if line.get("wav_file"):
        candidates.append(VO_DIR / Path(line["wav_file"]).name)
    candidates.append(VO_DIR / f"{lid}_{role}.wav")
    candidates.extend(sorted(VO_DIR.glob(f"{lid}_*.wav")))
    candidates.append(VO_DIR / f"{lid}.wav")
    return next((c for c in candidates if c.exists()), None)


def _fmt_srt_time(sec: float) -> str:
    sec = max(0.0, sec)
    ms_total = int(round(sec * 1000))
    h = ms_total // 3600000
    m = (ms_total % 3600000) // 60000
    s = (ms_total % 60000) // 1000
    ms = ms_total % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(lines: list[dict], measured_durs: dict[str, float]) -> Path:
    OUT_SRT.parent.mkdir(parents=True, exist_ok=True)
    entries = []
    for idx, line in enumerate(lines):
        lid = str(line.get("line_id") or line.get("id"))
        start_s = float(line.get("start_s", line.get("start_time_s", 0.0)))
        dur_s = measured_durs.get(lid, float(line.get("max_duration_s", line.get("duration_s", 2.0))))
        end_s = start_s + max(0.6, dur_s)
        if idx + 1 < len(lines):
            next_start = float(lines[idx + 1].get("start_s", lines[idx + 1].get("start_time_s", end_s + 0.1)))
            if end_s > next_start - 0.05:
                end_s = max(start_s + 0.4, next_start - 0.05)
        speaker = _display_speaker(line.get("role") or line.get("character") or line.get("speaker") or "")
        entries.append(
            f"{idx + 1}\n{_fmt_srt_time(start_s)} --> {_fmt_srt_time(end_s)}\n[{speaker}] {line['text'].strip()}\n"
        )
    OUT_SRT.write_text("\n".join(entries), encoding="utf-8")
    return OUT_SRT


def _merge_windows(windows: list[tuple[int, int]], pad_pre_ms: int = 160, pad_post_ms: int = 240, max_ms: int = 363000) -> list[tuple[int, int]]:
    if not windows:
        return []
    expanded = sorted((max(0, s - pad_pre_ms), min(max_ms, e + pad_post_ms)) for s, e in windows)
    merged = [expanded[0]]
    for s, e in expanded[1:]:
        if s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return merged


def _apply_smooth_ducking(music_bed: AudioSegment, windows: list[tuple[int, int]], duck_db: float = -5.5) -> AudioSegment:
    """Duck music cleanly under dialogue using crossfaded boundaries to eliminate clicks."""
    merged = _merge_windows(windows, max_ms=len(music_bed))
    if not merged:
        return music_bed
    ducked_bed = music_bed + duck_db
    out = AudioSegment.empty()
    cursor = 0
    ramp_ms = 60
    for s_ms, e_ms in merged:
        if s_ms > cursor:
            out += music_bed[cursor:s_ms]
        seg = ducked_bed[s_ms:e_ms]
        if len(seg) > ramp_ms * 2:
            # Blend slight fade at edges via crossfade-safe transition
            out = out.append(seg, crossfade=min(ramp_ms, len(out), len(seg) // 2)) if len(out) >= ramp_ms else out + seg
        else:
            out += seg
        cursor = e_ms
    if cursor < len(music_bed):
        tail = music_bed[cursor:]
        out = out.append(tail, crossfade=min(ramp_ms, len(out), len(tail) // 2)) if len(out) >= ramp_ms and len(tail) >= ramp_ms else out + tail
    return out[:len(music_bed)]


def build_master_mix(total_dur_s: float = 363.0) -> Path:
    total_ms = int(round(total_dur_s * 1000))
    master = AudioSegment.silent(duration=total_ms, frame_rate=SR).set_channels(2)
    music_bed = AudioSegment.silent(duration=total_ms, frame_rate=SR).set_channels(2)

    # 1. Crossfaded music bed
    for fname, start_s, end_s, gain, fi_ms, fo_ms in MUSIC_TIMELINE:
        p = ORIG_MUSIC / fname
        if not p.exists():
            print(f"[WARN] Missing music track {p}")
            continue
        seg = AudioSegment.from_file(p).set_frame_rate(SR).set_channels(2)
        dur_ms = int(round((end_s - start_s) * 1000))
        while len(seg) < dur_ms:
            seg = seg + seg
        seg = seg[:dur_ms].fade_in(fi_ms).fade_out(fo_ms)
        db = 20.0 * math.log10(max(0.05, gain))
        seg = seg + db
        music_bed = music_bed.overlay(seg, position=int(round(start_s * 1000)))

    # 2. Voiceovers + measured durations
    vo_track = AudioSegment.silent(duration=total_ms, frame_rate=SR).set_channels(2)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    lines = manifest.get("lines", manifest if isinstance(manifest, list) else [])
    speech_windows: list[tuple[int, int]] = []
    measured_durs: dict[str, float] = {}
    vo_count = 0

    for line in lines:
        lid = str(line.get("line_id") or line.get("id"))
        wav = _find_vo_wav(line)
        if wav is None:
            print(f"[WARN] Missing VO WAV for {lid}")
            continue
        clip = AudioSegment.from_wav(wav).set_frame_rate(SR).set_channels(2) + 2.5
        measured_durs[lid] = round(len(clip) / 1000.0, 3)
        pos_ms = int(round(float(line.get("start_s", line.get("start_time_s", 0.0))) * 1000))
        vo_track = vo_track.overlay(clip, position=pos_ms)
        speech_windows.append((pos_ms, pos_ms + len(clip)))
        vo_count += 1

    music_bed = _apply_smooth_ducking(music_bed, speech_windows, duck_db=-5.5)

    # 3. SFX cues (use docs/audio_cues.json if provided, else storyboard-synced DEFAULT_SFX_CUES)
    if CUES_PATH.exists():
        raw_cues = json.loads(CUES_PATH.read_text(encoding="utf-8"))
        cues = [(c["file"], float(c["time_s"]), float(c.get("gain_db", -2.0))) for c in raw_cues.get("cues", raw_cues if isinstance(raw_cues, list) else [])]
    else:
        cues = DEFAULT_SFX_CUES

    sfx_track = AudioSegment.silent(duration=total_ms, frame_rate=SR).set_channels(2)
    sfx_count = 0
    for fname, t_s, db in cues:
        p = SFX_DIR / fname
        if not p.exists():
            print(f"[WARN] Missing SFX cue {p}")
            continue
        clip = AudioSegment.from_file(p).set_frame_rate(SR).set_channels(2) + db
        sfx_track = sfx_track.overlay(clip, position=int(round(t_s * 1000)))
        sfx_count += 1

    master = master.overlay(music_bed).overlay(sfx_track).overlay(vo_track)
    OUT_MIX.parent.mkdir(parents=True, exist_ok=True)
    master.export(str(OUT_MIX), format="wav")

    # 4. Per-scene WAV slices
    SCENE_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for scene_id, s_s, e_s in SCENE_RANGES:
        s_ms = int(round(s_s * 1000))
        e_ms = int(round(e_s * 1000))
        scene_seg = master[s_ms:e_ms]
        scene_out = SCENE_AUDIO_DIR / f"{scene_id}.wav"
        scene_seg.export(str(scene_out), format="wav")

    # 5. Export SRT
    srt_path = build_srt(lines, measured_durs)
    print(f"Exported master_mix.wav ({total_dur_s}s, {vo_count} VO lines, {sfx_count} SFX cues), {len(SCENE_RANGES)} scene WAVs, and {srt_path.name}")
    return OUT_MIX


if __name__ == "__main__":
    build_master_mix()
