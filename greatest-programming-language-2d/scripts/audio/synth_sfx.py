"""Procedural stickman combat, sci-fi, glitch, thunder, wind, and HUD SFX synthesizer + CC0 curator."""
import subprocess
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language-2d")
SFX_DIR = ROOT / "audio" / "sfx"
ORIG_SFX = ROOT / "assets" / "audio_originals" / "sfx"
SR = 48000


def _save(name: str, data: np.ndarray) -> Path:
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    peak = float(np.max(np.abs(data))) + 1e-8
    data = (data / peak) * 0.88
    out = SFX_DIR / f"{name}.wav"
    sf.write(str(out), data.astype(np.float32), SR)
    return out


def make_portal_whoosh() -> Path:
    t = np.linspace(0, 1.4, int(SR * 1.4))
    freq = 120 + 680 * np.sin(np.pi * t / 1.4) ** 2
    phase = 2 * np.pi * np.cumsum(freq) / SR
    rng = np.random.default_rng(11)
    sig = 0.5 * np.sin(phase) + 0.25 * np.sin(phase * 2.01) + 0.15 * rng.standard_normal(len(t)) * np.sin(np.pi * t / 1.4)
    env = np.sin(np.pi * t / 1.4) ** 1.3
    return _save("portal_whoosh", sig * env)


def make_stickman_whoosh(dur: float = 0.36, name: str = "stickman_whoosh") -> Path:
    rng = np.random.default_rng(21 if name == "stickman_whoosh" else 22)
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    noise = rng.standard_normal(n)
    # Band-swept air rush + low tonal air sweep
    sweep = np.sin(2 * np.pi * np.cumsum(140 + 480 * np.sin(np.pi * t / dur)) / SR) * 0.35
    smooth = np.convolve(noise, np.ones(18) / 18.0, mode="same") - np.convolve(noise, np.ones(80) / 80.0, mode="same")
    env = (np.sin(np.pi * t / dur) ** 1.6) * np.exp(-1.5 * t)
    return _save(name, (smooth * 2.2 + sweep) * env)


def make_stickman_punch(heavy: bool = False) -> Path:
    dur = 0.38 if heavy else 0.24
    name = "stickman_heavy_impact" if heavy else "stickman_punch"
    rng = np.random.default_rng(31 if heavy else 32)
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    f0 = 190.0 if heavy else 260.0
    f1 = 42.0 if heavy else 68.0
    freq = f1 + (f0 - f1) * np.exp(-26.0 * t)
    thump = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp((-8.0 if heavy else -14.0) * t)
    snap = rng.standard_normal(n) * np.exp(-42.0 * t) * 0.75
    crunch = np.tanh((thump * 2.4 + snap) * (2.5 if heavy else 1.8))
    return _save(name, crunch)


def make_energy_sword_slash() -> Path:
    dur = 0.48
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    rng = np.random.default_rng(44)
    f = 320 + 1650 * np.exp(-6.5 * t)
    hum = 0.55 * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    shimmer = np.convolve(rng.standard_normal(n), np.ones(12) / 12.0, mode="same") * 1.4
    env = np.minimum(1.0, t / 0.025) * np.exp(-5.5 * t)
    return _save("energy_sword_slash", (hum + shimmer * 0.5) * env)


def make_shockwave_boom() -> Path:
    dur = 1.15
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    rng = np.random.default_rng(55)
    freq = 32.0 + 145.0 * np.exp(-9.0 * t)
    sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-2.8 * t)
    blast = np.convolve(rng.standard_normal(n), np.ones(24) / 24.0, mode="same") * np.exp(-5.2 * t)
    return _save("shockwave_boom", np.tanh((sub * 1.6 + blast * 1.4) * 1.4))


def make_segfault_glitch() -> Path:
    t = np.linspace(0, 1.1, int(SR * 1.1))
    rng = np.random.default_rng(42)
    sig = np.zeros_like(t)
    for i in range(0, len(t), SR // 30):
        f = rng.choice([95, 180, 420, 880, 1420, 2100])
        seg = slice(i, min(len(t), i + SR // 30))
        sig[seg] = np.sign(np.sin(2 * np.pi * f * t[seg])) * rng.uniform(0.3, 1.0)
    sig += 0.6 * np.sin(2 * np.pi * 72 * t) * (1 - t / 1.1)
    env = np.exp(-1.8 * t)
    return _save("segfault_glitch", sig * env)


def make_borrow_checker_shield() -> Path:
    t = np.linspace(0, 1.2, int(SR * 1.2))
    sig = (
        0.5 * np.sin(2 * np.pi * 220 * t)
        + 0.35 * np.sin(2 * np.pi * 330 * t)
        + 0.25 * np.sin(2 * np.pi * 660 * t)
        + 0.18 * np.sin(2 * np.pi * 1320 * t)
    )
    env = np.minimum(1.0, t / 0.08) * np.exp(-2.2 * t)
    return _save("borrow_checker_shield", sig * env)


def make_countdown_beep(pitch: float = 660.0, name: str = "countdown_beep", dur: float = 0.35) -> Path:
    t = np.linspace(0, dur, int(SR * dur))
    sig = 0.7 * np.sin(2 * np.pi * pitch * t) + 0.3 * np.sin(2 * np.pi * pitch * 2 * t)
    env = np.minimum(1.0, t / 0.015) * np.exp(-6.5 * t)
    return _save(name, sig * env)


def make_mountain_storm_ambience(dur: float = 12.0) -> Path:
    rng = np.random.default_rng(7)
    n = int(SR * dur)
    noise = rng.standard_normal(n)
    kernel = np.ones(120) / 120.0
    wind = np.convolve(noise, kernel, mode="same")
    t = np.linspace(0, dur, n)
    lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.17 * t)
    return _save("mountain_wind_loop", wind * lfo)


def make_thunder_crack() -> Path:
    rng = np.random.default_rng(99)
    t = np.linspace(0, 3.2, int(SR * 3.2))
    noise = rng.standard_normal(len(t))
    crack = noise * np.exp(-14.0 * t)
    rumble = np.convolve(noise, np.ones(260) / 260.0, mode="same") * np.exp(-1.1 * t) * 3.0
    return _save("thunder_crack", crack * 0.7 + rumble)


def make_hud_pop() -> Path:
    t = np.linspace(0, 0.22, int(SR * 0.22))
    f = 520 + 980 * (t / 0.22)
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR)
    env = np.minimum(1.0, t / 0.01) * np.exp(-12.0 * t)
    return _save("hud_pop", sig * env)


def make_electric_arc() -> Path:
    dur = 0.55
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    rng = np.random.default_rng(77)
    crackles = np.sign(rng.standard_normal(n)) * (rng.random(n) > 0.86)
    buzz = np.sin(2 * np.pi * 120 * t) * 0.4 + np.sin(2 * np.pi * 240 * t) * 0.3
    env = np.minimum(1.0, t / 0.02) * np.exp(-4.2 * t)
    return _save("electric_arc", (crackles * 0.7 + buzz) * env)


def make_crown_chime() -> Path:
    dur = 1.8
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    notes = [523.25, 659.25, 783.99, 1046.5]
    sig = np.zeros(n)
    for idx, f in enumerate(notes):
        onset = idx * 0.11
        mask = t >= onset
        dt = np.maximum(0.0, t - onset)
        sig[mask] += (0.55 * np.sin(2 * np.pi * f * dt[mask]) + 0.2 * np.sin(2 * np.pi * f * 2 * dt[mask])) * np.exp(-2.4 * dt[mask])
    return _save("crown_chime", sig)


def curate_cc0_wavs() -> list[Path]:
    """Convert selected CC0 OGA SFX clips into 48kHz mono WAVs in audio/sfx/ for direct scene use."""
    curated = {
        "cc0_hit_01": ORIG_SFX / "oga_100_cc0_sfx" / "hit_01.ogg",
        "cc0_hit_02": ORIG_SFX / "oga_100_cc0_sfx" / "hit_02.ogg",
        "cc0_explosion": ORIG_SFX / "oga_100_cc0_sfx" / "explosion.ogg",
        "cc0_slam_01": ORIG_SFX / "oga_100_cc0_sfx" / "slam_01.ogg",
        "cc0_bell_gong": ORIG_SFX / "oga_100_cc0_sfx" / "gong_01.ogg",
        "cc0_spring_boing": ORIG_SFX / "oga_100_cc0_sfx" / "spring_01.ogg",
        "cc0_metal_clang": ORIG_SFX / "oga_metal_wood" / "metal_hit_01.ogg",
        "cc0_metal_gate_open": ORIG_SFX / "oga_metal_wood" / "metal_open_01.ogg",
        "cc0_wood_break": ORIG_SFX / "oga_metal_wood" / "wood_breaking_01.ogg",
        "cc0_footstep_01": ORIG_SFX / "oga_100_cc0_sfx_2" / "sfx100v2_footstep_01.ogg",
        "cc0_laser_01": ORIG_SFX / "oga_digital_scifi" / "laser1.mp3",
        "cc0_laser_05": ORIG_SFX / "oga_digital_scifi" / "laser5.mp3",
        "cc0_powerup": ORIG_SFX / "oga_digital_scifi" / "powerUp7.mp3",
        "cc0_phaser_portal": ORIG_SFX / "oga_digital_scifi" / "phaserUp4.mp3",
        "cc0_zap": ORIG_SFX / "oga_digital_scifi" / "zapTwoTone.mp3",
    }
    exported = []
    for name, src in curated.items():
        if not src.exists():
            print(f"[WARN] Missing CC0 source: {src}")
            continue
        dst = SFX_DIR / f"{name}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(src), "-ar", str(SR), "-ac", "1", str(dst)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        exported.append(dst)
    return exported


def main():
    synth_files = [
        make_portal_whoosh(),
        make_stickman_whoosh(0.32, "stickman_whoosh"),
        make_stickman_whoosh(0.55, "stickman_dash_whoosh"),
        make_stickman_punch(heavy=False),
        make_stickman_punch(heavy=True),
        make_energy_sword_slash(),
        make_shockwave_boom(),
        make_segfault_glitch(),
        make_borrow_checker_shield(),
        make_countdown_beep(587.3, "countdown_321", 0.35),
        make_countdown_beep(1174.7, "countdown_execute", 0.75),
        make_mountain_storm_ambience(12.0),
        make_thunder_crack(),
        make_hud_pop(),
        make_electric_arc(),
        make_crown_chime(),
    ]
    cc0_files = curate_cc0_wavs()
    print(f"Synthesized {len(synth_files)} custom SFX + curated {len(cc0_files)} CC0 WAV SFX in {SFX_DIR}")


if __name__ == "__main__":
    main()
