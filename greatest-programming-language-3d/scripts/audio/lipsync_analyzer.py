"""Automated audio-envelope & spectral lip-sync analyzer -> per-frame Blender shape key curves."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
VO_DIR = ROOT / "audio" / "voiceovers"
FPS = 24


def analyze_wav_to_visemes(wav_path: Path, fps=FPS):
    """Analyze a voice WAV file into per-frame weights for Mouth_Open_A, Mouth_Wide_E, Mouth_Round_O."""
    data, sr = sf.read(str(wav_path))
    if data.ndim > 1:
        data = data.mean(axis=1)
    samples_per_frame = int(sr / fps)
    n_frames = max(1, len(data) // samples_per_frame)
    frames = []
    peak_rms = 1e-6
    rms_list = []
    cent_list = []

    for i in range(n_frames):
        chunk = data[i * samples_per_frame : (i + 1) * samples_per_frame]
        rms = float(np.sqrt(np.mean(chunk ** 2)))
        rms_list.append(rms)
        peak_rms = max(peak_rms, rms)
        # Spectral centroid approximates vowel brightness (high -> E, mid -> A, low -> O)
        spec = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
        freqs = np.fft.rfftfreq(len(chunk), 1.0 / sr)
        centroid = float(np.sum(freqs * spec) / (np.sum(spec) + 1e-8))
        cent_list.append(centroid)

    for i in range(n_frames):
        energy = min(1.0, (rms_list[i] / peak_rms) * 1.35)
        if energy < 0.08:
            frames.append({"A": 0.0, "E": 0.0, "O": 0.0})
            continue
        c = cent_list[i]
        if c < 950:
            frames.append({"A": round(energy * 0.25, 3), "E": 0.0, "O": round(energy * 0.85, 3)})
        elif c > 2100:
            frames.append({"A": round(energy * 0.20, 3), "E": round(energy * 0.88, 3), "O": 0.0})
        else:
            frames.append({"A": round(energy * 0.92, 3), "E": round(energy * 0.15, 3), "O": round(energy * 0.10, 3)})

    return {"duration_s": round(len(data) / sr, 3), "fps": fps, "frames": frames}


def main():
    out = {}
    for wav in sorted(VO_DIR.glob("*.wav")):
        out[wav.stem] = analyze_wav_to_visemes(wav)
    dest = VO_DIR / "lipsync_curves.json"
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Generated lip-sync curves for {len(out)} dialogue clips -> {dest}")


if __name__ == "__main__":
    main()
