"""Automated 30fps audio-envelope & spectral lip-sync analyzer -> audio/voiceovers/lipsync.json."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language-2d")
MANIFEST_PATH = ROOT / "docs" / "voice_manifest.json"
VO_DIR = ROOT / "audio" / "voiceovers"
FPS = 30


def analyze_wav(wav_path: Path, fps: int = FPS) -> dict:
    """Analyze a voice WAV into 30fps mouth-openness amplitude envelope + vowel visemes + measured duration_s."""
    data, sr = sf.read(str(wav_path))
    if data.ndim > 1:
        data = data.mean(axis=1)
    duration_s = float(len(data) / sr) if sr > 0 else 0.0
    n_frames = max(1, int(np.ceil(duration_s * fps)))

    rms_list = []
    cent_list = []
    peak_rms = 1e-6

    for i in range(n_frames):
        s_idx = int(round(i * sr / fps))
        e_idx = int(round((i + 1) * sr / fps))
        chunk = data[s_idx:e_idx]
        if len(chunk) == 0:
            rms_list.append(0.0)
            cent_list.append(1200.0)
            continue
        rms = float(np.sqrt(np.mean(chunk ** 2)))
        rms_list.append(rms)
        peak_rms = max(peak_rms, rms)
        if len(chunk) >= 16:
            spec = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
            freqs = np.fft.rfftfreq(len(chunk), 1.0 / sr)
            centroid = float(np.sum(freqs * spec) / (np.sum(spec) + 1e-8))
        else:
            centroid = 1200.0
        cent_list.append(centroid)

    # Smooth amplitude slightly while preserving crisp consonant-to-vowel articulation
    raw_env = [min(1.0, (r / peak_rms) * 1.4) for r in rms_list]
    amplitude = []
    visemes = []
    for i in range(n_frames):
        prev_e = raw_env[i - 1] if i > 0 else raw_env[i]
        next_e = raw_env[i + 1] if i + 1 < n_frames else raw_env[i]
        energy = 0.2 * prev_e + 0.6 * raw_env[i] + 0.2 * next_e
        if energy < 0.07:
            amplitude.append(0.0)
            visemes.append({"open": 0.0, "A": 0.0, "E": 0.0, "O": 0.0})
            continue
        amp = round(float(min(1.0, energy)), 3)
        amplitude.append(amp)
        c = cent_list[i]
        if c < 950:
            visemes.append({"open": amp, "A": round(amp * 0.25, 3), "E": 0.0, "O": round(amp * 0.85, 3)})
        elif c > 2100:
            visemes.append({"open": amp, "A": round(amp * 0.20, 3), "E": round(amp * 0.88, 3), "O": 0.0})
        else:
            visemes.append({"open": amp, "A": round(amp * 0.92, 3), "E": round(amp * 0.15, 3), "O": round(amp * 0.10, 3)})

    return {
        "duration_s": round(duration_s, 3),
        "fps": fps,
        "frame_count": n_frames,
        "amplitude": amplitude,
        "visemes": visemes,
    }


def main():
    VO_DIR.mkdir(parents=True, exist_ok=True)
    out: dict = {}

    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        lines = manifest.get("lines", manifest if isinstance(manifest, list) else [])
        for line in lines:
            lid = str(line.get("line_id") or line.get("id") or "")
            # Match either <id>_<role>.wav or <id>.wav or explicit wav_file
            candidates = []
            if line.get("wav_file"):
                candidates.append(VO_DIR / Path(line["wav_file"]).name)
            candidates.extend(sorted(VO_DIR.glob(f"{lid}_*.wav")))
            candidates.append(VO_DIR / f"{lid}.wav")
            wav_path = next((c for c in candidates if c.exists()), None)
            if wav_path is None:
                continue
            entry = analyze_wav(wav_path, fps=FPS)
            entry["id"] = lid
            entry["role"] = line.get("role") or line.get("character") or line.get("speaker") or ""
            entry["wav_file"] = wav_path.name
            out[lid] = entry
    else:
        for wav_path in sorted(VO_DIR.glob("*.wav")):
            entry = analyze_wav(wav_path, fps=FPS)
            entry["id"] = wav_path.stem
            entry["wav_file"] = wav_path.name
            out[wav_path.stem] = entry

    dest = VO_DIR / "lipsync.json"
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Generated 30fps lipsync.json for {len(out)} dialogue clips -> {dest}")


if __name__ == "__main__":
    main()
