"""Full audio mixing pipeline: combines scene music, synced CC0/original SFX, and Fish Audio voiceovers."""
import json
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
MANIFEST_PATH = ROOT / "docs" / "voice_casting_manifest.json"
ORIG_MUSIC = ROOT / "assets" / "audio_originals" / "music"
SFX_DIR = ROOT / "audio" / "sfx"
VO_DIR = ROOT / "audio" / "voiceovers"
OUT_MIX = ROOT / "audio" / "master_mix.wav"

# Music timeline mapping matching brief's emotional arc (0:00 - 5:45)
MUSIC_TIMELINE = [
    ("01_opening_epic_unease.mp3",              0.0,   31.0,  0.32),
    ("02_arrivals_the_complex.mp3",             30.0,  76.0,  0.26),
    ("03_countdown_exciting_trailer.mp3",       75.0,  96.0,  0.34),
    ("04_race_undaunted.mp3",                   95.0,  126.0, 0.30),
    ("05_memory_forest_crossing_the_chasm.mp3", 125.0, 161.0, 0.28),
    ("06_ai_storm_volatile_reaction.mp3",       160.0, 191.0, 0.34),
    ("07_alliance_all_this.mp3",                190.0, 226.0, 0.30),
    ("08_final_climb_heroic_age.mp3",           225.0, 271.0, 0.38),
    ("09_revelation_emotional.mp3",             270.0, 326.0, 0.32),
    ("10_ending_triumphant.mp3",                324.0, 345.0, 0.42),
]


def build_master_mix(total_dur_s=345.0):
    """Mix background music (crossfaded & ducked under dialogue) + SFX + voiceovers into 48kHz stereo WAV."""
    from pydub import AudioSegment

    master = AudioSegment.silent(duration=int(total_dur_s * 1000), frame_rate=48000).set_channels(2)
    music_bed = AudioSegment.silent(duration=int(total_dur_s * 1000), frame_rate=48000).set_channels(2)

    # 1. Lay down crossfaded music bed
    for fname, start_s, end_s, gain in MUSIC_TIMELINE:
        p = ORIG_MUSIC / fname
        if not p.exists():
            print(f"[WARN] Missing music track {p}")
            continue
        seg = AudioSegment.from_file(p).set_frame_rate(48000).set_channels(2)
        dur_ms = int((end_s - start_s) * 1000)
        while len(seg) < dur_ms:
            seg = seg + seg
        seg = seg[:dur_ms].fade_in(1200).fade_out(1400)
        # Convert linear gain to dB
        import math
        db = 20.0 * math.log10(max(0.05, gain))
        seg = seg + db
        music_bed = music_bed.overlay(seg, position=int(start_s * 1000))

    # 2. Overlay voiceover lines & track speech windows for gentle music ducking
    vo_track = AudioSegment.silent(duration=int(total_dur_s * 1000), frame_rate=48000).set_channels(2)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    speech_windows = []
    vo_count = 0
    for line in manifest["lines"]:
        wav = VO_DIR / f"{line['id']}_{line['role']}.wav"
        if not wav.exists():
            continue
        clip = AudioSegment.from_wav(wav).set_frame_rate(48000).set_channels(2) + 2.5
        pos_ms = int(line["start_s"] * 1000)
        vo_track = vo_track.overlay(clip, position=pos_ms)
        speech_windows.append((pos_ms, pos_ms + len(clip)))
        vo_count += 1

    # Duck music by -4.5 dB during dialogue so every line is crystal clear
    if speech_windows:
        ducked = AudioSegment.empty()
        cursor = 0
        speech_windows.sort()
        for s_ms, e_ms in speech_windows:
            s_ms = max(cursor, s_ms - 120)
            e_ms = min(len(music_bed), e_ms + 180)
            if s_ms > cursor:
                ducked += music_bed[cursor:s_ms]
            if e_ms > s_ms:
                ducked += (music_bed[s_ms:e_ms] - 4.5)
                cursor = e_ms
        if cursor < len(music_bed):
            ducked += music_bed[cursor:]
        music_bed = ducked[:len(master)]

    # 3. Overlay key action SFX cues
    sfx_cues = [
        ("portal_whoosh.wav", 39.2, -3.0),
        ("hud_pop.wav", 35.0, -5.0),
        ("hud_pop.wav", 40.5, -5.0),
        ("hud_pop.wav", 46.0, -5.0),
        ("countdown_321.wav", 88.5, -1.0),
        ("countdown_321.wav", 89.6, -1.0),
        ("countdown_321.wav", 90.7, -1.0),
        ("countdown_execute.wav", 91.8, 0.0),
        ("segfault_glitch.wav", 131.5, -1.0),
        ("borrow_checker_shield.wav", 141.0, -2.0),
        ("thunder_crack.wav", 162.0, -2.0),
        ("thunder_crack.wav", 232.0, -1.0),
        ("thunder_crack.wav", 252.0, -1.5),
    ]
    sfx_track = AudioSegment.silent(duration=int(total_dur_s * 1000), frame_rate=48000).set_channels(2)
    for fname, t_s, db in sfx_cues:
        p = SFX_DIR / fname
        if p.exists():
            clip = AudioSegment.from_file(p).set_frame_rate(48000).set_channels(2) + db
            sfx_track = sfx_track.overlay(clip, position=int(t_s * 1000))

    master = master.overlay(music_bed).overlay(sfx_track).overlay(vo_track)
    OUT_MIX.parent.mkdir(parents=True, exist_ok=True)
    master.export(str(OUT_MIX), format="wav")
    print(f"Exported master mix ({total_dur_s}s, {vo_count} VO lines) -> {OUT_MIX}")
    return OUT_MIX


if __name__ == "__main__":
    build_master_mix()
