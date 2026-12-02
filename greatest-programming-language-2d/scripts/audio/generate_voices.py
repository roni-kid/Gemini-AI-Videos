"""Fresh voiceover synthesis for every line in docs/voice_manifest.json.

Primary: Fish Audio API (`s2.1-pro-free` / `s1`) using FISH_API_KEY from .env.
Automatic Fallback: local pocket-tts -> piper -> pyttsx3 (Windows SAPI5),
followed by per-character FFmpeg pitch/EQ/reverb mastering so all 8 languages,
Narrator, Announcer, and Assembly sound completely distinct.
"""
import json
import os
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language-2d")
FALLBACK_ENV = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language\.env")
MANIFEST_PATH = ROOT / "docs" / "voice_manifest.json"
OUT_DIR = ROOT / "audio" / "voiceovers"
RAW_DIR = OUT_DIR / "raw"

# Known clean Fish Audio reference voice ID + distinct FFmpeg sculpting per role
DEFAULT_REF_ID = "933563129e564b19a115bedd57b7406a"

ROLE_MASTERING = {
    "narrator":   {"ref_id": "bf322df2096a46f18c579d0baa36f41d", "tag": "[calm] ",      "rate_mult": 0.94, "af": "asetrate=48000*0.92,aresample=48000,atempo=1.06,equalizer=f=90:t=q:w=1.2:g=4,aecho=0.8:0.75:45:0.22,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "announcer":  {"ref_id": "90e65eaaf50e4470b8e6d43ee6afd7d5", "tag": "[confident] ", "rate_mult": 1.00, "af": "flanger=delay=3:depth=1.1:speed=0.4,aecho=0.8:0.85:55|105:0.30|0.18,loudnorm=I=-15:TP=-1.5:LRA=11"},
    "python":     {"ref_id": "933563129e564b19a115bedd57b7406a", "tag": "[confident] ", "rate_mult": 1.02, "af": "highpass=f=85,equalizer=f=2400:t=q:w=1.4:g=2,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "cpp":        {"ref_id": "a2346273eb314b6cb82ba83dbc9d9fee", "tag": "[serious] ",   "rate_mult": 0.98, "af": "asetrate=48000*0.94,aresample=48000,atempo=1.06,equalizer=f=120:t=q:w=1.0:g=4,aecho=0.8:0.6:16:0.12,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "javascript": {"ref_id": "e9e9d36027424e55ac3faa620f78a72b", "tag": "[excited] ",   "rate_mult": 1.08, "af": "asetrate=48000*1.04,aresample=48000,atempo=0.98,equalizer=f=3400:t=q:w=1.5:g=3,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "java":       {"ref_id": "c5f56a6cc2ec4fa8920cb4c5889a3fb7", "tag": "[calm] ",      "rate_mult": 0.97, "af": "asetrate=48000*0.95,aresample=48000,atempo=1.04,equalizer=f=150:t=q:w=1.2:g=3,aecho=0.8:0.65:22:0.14,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "csharp":     {"ref_id": "711cf3ed00ab441a8f54a45058047b7a", "tag": "[confident] ", "rate_mult": 1.00, "af": "highpass=f=85,equalizer=f=2800:t=q:w=1.2:g=2.5,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "rust":       {"ref_id": "d749b2a0323745395cc124c4c0d5c8e",  "tag": "[serious] ",   "rate_mult": 0.96, "af": "asetrate=48000*0.93,aresample=48000,atempo=1.06,equalizer=f=240:t=q:w=1.5:g=3,aecho=0.8:0.6:14:0.10,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "c_lang":     {"ref_id": "bf322df2096a46f18c579d0baa36f41d", "tag": "[calm] ",      "rate_mult": 0.92, "af": "asetrate=48000*0.84,aresample=48000,atempo=1.14,highpass=f=110,lowpass=f=6800,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "go_lang":    {"ref_id": "52e0660e03fe4f9a8d2336f67cab5440", "tag": "[confident] ", "rate_mult": 1.06, "af": "asetrate=48000*1.03,aresample=48000,atempo=1.02,equalizer=f=3800:t=q:w=1.5:g=2.5,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "assembly":   {"ref_id": "88872b3d83694d8490b55d75480205a0", "tag": "[serious] ",   "rate_mult": 0.85, "af": "asetrate=48000*0.78,aresample=48000,atempo=1.20,equalizer=f=80:t=q:w=1.0:g=6,aecho=0.8:0.8:65:0.32,loudnorm=I=-16:TP=-1.5:LRA=11"},
}

ROLE_ALIASES = {
    "c": "c_lang",
    "c_lang": "c_lang",
    "go": "go_lang",
    "go_lang": "go_lang",
    "c++": "cpp",
    "cpp": "cpp",
    "c#": "csharp",
    "csharp": "csharp",
    "js": "javascript",
    "javascript": "javascript",
    "py": "python",
    "python": "python",
    "java": "java",
    "rust": "rust",
    "assembly": "assembly",
    "asm": "assembly",
    "narrator": "narrator",
    "announcer": "announcer",
}


def normalize_role(raw_role: str) -> str:
    key = (raw_role or "python").strip().lower().replace(" ", "_")
    return ROLE_ALIASES.get(key, key)


def load_dotenv() -> None:
    for env_path in (ROOT / ".env", FALLBACK_ENV):
        if not env_path.exists():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and v and not os.environ.get(k):
                os.environ[k] = v


def synthesize_fish_audio(text: str, api_key: str, reference_id: str, out_audio: Path) -> bool:
    if not api_key:
        return False
    payload = {
        "text": text,
        "reference_id": reference_id,
        "format": "mp3",
    }
    for model_name in ("s2.1-pro-free", "s1", "speech-1.6"):
        req = urllib.request.Request(
            "https://api.fish.audio/v1/tts",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0",
                "model": model_name,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = resp.read()
                if len(data) > 512:
                    out_audio.write_bytes(data)
                    return True
        except Exception as e:
            print(f"  [Fish:{model_name}] fallback trigger: {e}")
    return False


_POCKET_MODEL = None
_POCKET_STATE = None


def synthesize_local_fallback(text: str, role: str, out_wav: Path) -> str:
    """Fallback chain: pocket-tts -> piper -> Windows SAPI5 (pyttsx3)."""
    global _POCKET_MODEL, _POCKET_STATE
    # 1. Try pocket-tts if cached/loadable offline
    try:
        from pocket_tts import TTSModel
        import soundfile as sf
        if _POCKET_MODEL is None:
            _POCKET_MODEL = TTSModel.load_model()
            _POCKET_STATE = _POCKET_MODEL.get_state_for_audio_prompt("alba")
        audio = _POCKET_MODEL.generate_audio(_POCKET_STATE, text)
        sf.write(str(out_wav), audio.numpy(), _POCKET_MODEL.sample_rate)
        if out_wav.exists() and out_wav.stat().st_size > 1000:
            return "pocket-tts"
    except Exception:
        pass

    # 2. Try piper if a model exists
    for onnx in Path.home().rglob("*.onnx"):
        if "piper" in str(onnx).lower() or "en_" in onnx.name.lower():
            try:
                subprocess.run(
                    ["piper", "--model", str(onnx), "--output_file", str(out_wav)],
                    input=text.encode("utf-8"),
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if out_wav.exists() and out_wav.stat().st_size > 1000:
                    return f"piper:{onnx.name}"
            except Exception:
                pass

    # 3. Reliable offline Windows SAPI5 via pyttsx3
    import pyttsx3
    engine = pyttsx3.init()
    rate_mult = ROLE_MASTERING.get(role, {}).get("rate_mult", 1.0)
    engine.setProperty("rate", int(175 * rate_mult))
    voices = engine.getProperty("voices")
    if voices:
        # Alternate male/female/available SAPI voices across roles when present
        idx = 0 if role not in ("javascript", "go_lang", "csharp") else min(1, len(voices) - 1)
        engine.setProperty("voice", voices[idx].id)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        engine.save_to_file(text, str(tmp_path))
        engine.runAndWait()
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tmp_path), "-ar", "48000", "-ac", "1", str(out_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    return "sapi5"


def master_line(raw_path: Path, out_wav: Path, af: str, max_duration_s: float | None = None) -> float:
    import soundfile as sf
    # Step 1: Trim leading/trailing silence and apply character pitch/EQ/reverb
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_path),
            "-af", f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,{af},aresample=48000",
            "-ar", "48000", "-ac", "1", str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    data, sr = sf.read(str(out_wav))
    dur = len(data) / sr
    # Step 2: Fit comfortably within max_duration_s so dialogue never overlaps the next line
    if max_duration_s and dur > max_duration_s - 0.08:
        target = max(0.45, max_duration_s - 0.08)
        tempo = min(1.45, dur / target)
        tmp_wav = out_wav.with_suffix(".tmp.wav")
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(out_wav),
                "-af", f"atempo={tempo:.4f},aresample=48000",
                "-ar", "48000", "-ac", "1", str(tmp_wav),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        tmp_wav.replace(out_wav)
        data, sr = sf.read(str(out_wav))
        dur = len(data) / sr
    return round(float(dur), 3)


def main():
    load_dotenv()
    api_key = os.environ.get("FISH_API_KEY", "").strip()
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Missing {MANIFEST_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    lines = manifest.get("lines", manifest if isinstance(manifest, list) else [])
    counts = {"fish": 0, "fallback": 0}

    for idx, line in enumerate(lines, start=1):
        lid = str(line.get("line_id") or line.get("id"))
        raw_role = line.get("role") or line.get("character") or line.get("speaker") or "python"
        role = normalize_role(raw_role)
        text = line["text"].strip()
        max_dur = line.get("max_duration_s")
        cfg = ROLE_MASTERING.get(role, ROLE_MASTERING["python"])

        raw_mp3 = RAW_DIR / f"{lid}_{role}.mp3"
        raw_wav = RAW_DIR / f"{lid}_{role}_local.wav"
        out_wav = OUT_DIR / f"{lid}_{role}.wav"

        ref_id = cfg.get("ref_id", DEFAULT_REF_ID)
        print(f"[{idx:02d}/{len(lines)}] {lid} ({role}): {text[:55]}...")
        tagged_text = cfg["tag"] + text
        used_fish = synthesize_fish_audio(tagged_text, api_key, ref_id, raw_mp3)
        if not used_fish and ref_id != DEFAULT_REF_ID:
            used_fish = synthesize_fish_audio(tagged_text, api_key, DEFAULT_REF_ID, raw_mp3)
        if used_fish:
            dur = master_line(raw_mp3, out_wav, cfg["af"], max_dur)
            counts["fish"] += 1
            print(f"  -> Fish Audio OK ({dur:.2f}s / max {max_dur}s)")
        else:
            backend = synthesize_local_fallback(text, role, raw_wav)
            dur = master_line(raw_wav, out_wav, cfg["af"], max_dur)
            counts["fallback"] += 1
            print(f"  -> Fallback ({backend}) OK ({dur:.2f}s / max {max_dur}s)")

    print(f"\nALL {len(lines)} VOICEOVER LINES GENERATED! (fish={counts['fish']}, fallback={counts['fallback']})")


if __name__ == "__main__":
    main()
