"""Generate all 45 character voiceovers via Fish Audio s2.1-pro-free + FFmpeg character vocal mastering."""
import json
import os
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
MANIFEST_PATH = ROOT / "docs" / "voice_casting_manifest.json"
OUT_DIR = ROOT / "audio" / "voiceovers"
RAW_DIR = OUT_DIR / "raw"
DEFAULT_REF_ID = "933563129e564b19a115bedd57b7406a"

# Distinct vocal pitch/timbre/reverb mastering per character so every language sounds unmistakable!
ROLE_MASTERING = {
    "narrator":   {"tag": "[calm] ",      "af": "asetrate=48000*0.86,aresample=48000,atempo=1.12,equalizer=f=90:t=q:w=1.2:g=5,aecho=0.8:0.75:45:0.25,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "announcer":  {"tag": "[confident] ", "af": "asetrate=48000*0.88,aresample=48000,atempo=1.10,flanger=delay=3:depth=1.2:speed=0.4,aecho=0.8:0.85:55|105:0.32|0.20,loudnorm=I=-15:TP=-1.5:LRA=11"},
    "python":     {"tag": "[confident] ", "af": "highpass=f=85,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "cpp":        {"tag": "[serious] ",   "af": "asetrate=48000*0.88,aresample=48000,atempo=1.13,equalizer=f=120:t=q:w=1.0:g=4,aecho=0.8:0.6:16:0.14,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "javascript": {"tag": "[excited] ",   "af": "asetrate=48000*1.08,aresample=48000,atempo=0.96,equalizer=f=3400:t=q:w=1.5:g=3,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "java":       {"tag": "[calm] ",      "af": "asetrate=48000*0.92,aresample=48000,atempo=1.06,equalizer=f=150:t=q:w=1.2:g=3,aecho=0.8:0.65:22:0.16,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "csharp":     {"tag": "[confident] ", "af": "asetrate=48000*0.97,aresample=48000,atempo=1.03,highpass=f=85,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "rust":       {"tag": "[serious] ",   "af": "asetrate=48000*0.93,aresample=48000,atempo=1.05,equalizer=f=240:t=q:w=1.5:g=2,aecho=0.8:0.6:14:0.12,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "c_lang":     {"tag": "[calm] ",      "af": "asetrate=48000*0.84,aresample=48000,atempo=1.14,highpass=f=110,lowpass=f=6800,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "go_lang":    {"tag": "[confident] ", "af": "asetrate=48000*1.04,aresample=48000,atempo=1.02,equalizer=f=3800:t=q:w=1.5:g=2,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "typescript": {"tag": "[nervous] ",   "af": "asetrate=48000*1.06,aresample=48000,atempo=0.98,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "html":       {"tag": "[excited] ",   "af": "asetrate=48000*1.16,aresample=48000,atempo=0.90,loudnorm=I=-16:TP=-1.5:LRA=11"},
    "assembly":   {"tag": "[serious] ",   "af": "asetrate=48000*0.76,aresample=48000,atempo=1.22,equalizer=f=80:t=q:w=1.0:g=6,aecho=0.8:0.8:65:0.32,loudnorm=I=-16:TP=-1.5:LRA=11"},
}


def load_dotenv():
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and not os.environ.get(k):
            os.environ[k] = v


def synthesize_fish_audio(text: str, api_key: str, reference_id: str, out_mp3: Path):
    payload = {
        "text": text,
        "reference_id": reference_id,
        "format": "mp3",
    }
    req = urllib.request.Request(
        "https://api.fish.audio/v1/tts",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "model": "s2.1-pro-free",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        out_mp3.write_bytes(resp.read())


def master_line(raw_path: Path, out_wav: Path, af: str):
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_path), "-af", af, "-ar", "48000", "-ac", "1", str(out_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main():
    load_dotenv()
    api_key = os.environ.get("FISH_API_KEY", "").strip()
    if not api_key:
        print("ERROR: Paste your Fish Audio API key into .env (FISH_API_KEY=...) before running.")
        raise SystemExit(2)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for idx, line in enumerate(manifest["lines"], start=1):
        lid = line["id"]
        role = line["role"]
        raw_mp3 = RAW_DIR / f"{lid}_{role}.mp3"
        out_wav = OUT_DIR / f"{lid}_{role}.wav"
        if out_wav.exists() and out_wav.stat().st_size > 2000:
            print(f"[{idx:02d}/{len(manifest['lines'])}] CACHED {out_wav.name}")
            continue
        cfg = ROLE_MASTERING.get(role, ROLE_MASTERING["python"])
        tagged_text = cfg["tag"] + line["text"]
        print(f"[{idx:02d}/{len(manifest['lines'])}] FISH {lid} ({role}): {line['text'][:52]}...")
        synthesize_fish_audio(tagged_text, api_key, DEFAULT_REF_ID, raw_mp3)
        master_line(raw_mp3, out_wav, cfg["af"])

    print("\nALL 45 FISH AUDIO VOICEOVER LINES GENERATED & MASTERED!")


if __name__ == "__main__":
    main()
