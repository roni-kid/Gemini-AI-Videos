"""
TTS Audio Synthesis & Spectral Lip-Sync Extraction
==================================================
Synthesizes distinct spoken greetings for each CEO via Windows WinRT
SpeechSynthesizer + FFmpeg Rubberband pitch/formant shaping, and extracts
frame-synchronized (mouth_open, mouth_wide) trajectories from the final WAV.
"""

from __future__ import annotations

import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class VoiceConfig:
    winrt_voice: str
    rate: float
    pitch: float
    preserve_formant: bool = True


def _synthesize_winrt_wav(text_part1: str, text_part2: str, voice: VoiceConfig, raw_wav: Path) -> None:
    """Invoke Windows WinRT SpeechSynthesizer via PowerShell to emit a clean WAV."""
    ssml = (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
        f'<prosody rate="{voice.rate:.2f}">'
        f"{text_part1} "
        '<break time="190ms"/>'
        f"{text_part2}"
        "</prosody></speak>"
    )
    ps_script = f"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
}})[0]
Function Await($WinRtTask, $ResultType) {{
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}}
[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime] | Out-Null
$synth = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$chosen = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices |
    Where-Object {{ $_.DisplayName -eq '{voice.winrt_voice}' }} |
    Select-Object -First 1
if ($null -ne $chosen) {{ $synth.Voice = $chosen }}
$ssml = @'
{ssml}
'@
$stream = Await ($synth.SynthesizeSsmlToStreamAsync($ssml)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
$netStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
$reader = New-Object System.IO.BinaryReader($netStream)
$bytes = $reader.ReadBytes([int]$stream.Size)
[System.IO.File]::WriteAllBytes('{str(raw_wav)}', $bytes)
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        check=True,
        capture_output=True,
        text=True,
    )


def _master_audio_file(src_audio: Path, final_wav: Path, af_prefix: str = "") -> float:
    """Apply filter chain, add lead/trail silence, normalize peak, and save 44.1kHz stereo WAV."""
    final_wav.parent.mkdir(parents=True, exist_ok=True)
    af_parts = [p for p in (af_prefix, "acompressor=threshold=-20dB:ratio=2.4:attack=8:release=90", "adelay=350|350", "apad=pad_dur=0.65") if p]
    with tempfile.TemporaryDirectory() as tmpdir:
        shaped_wav = Path(tmpdir) / "shaped.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(src_audio),
                "-af",
                ",".join(af_parts),
                "-ar",
                "44100",
                "-ac",
                "2",
                "-c:a",
                "pcm_s16le",
                str(shaped_wav),
            ],
            check=True,
            capture_output=True,
        )

        with wave.open(str(shaped_wav), "rb") as wf:
            n_channels = wf.getnchannels()
            sample_rate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())

        pcm = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
        peak = float(np.max(np.abs(pcm))) if pcm.size else 1.0
        if peak > 0:
            pcm *= (32767.0 * 0.84) / peak
        pcm_int16 = np.clip(np.round(pcm), -32768, 32767).astype(np.int16)

        with wave.open(str(final_wav), "wb") as wf_out:
            wf_out.setnchannels(n_channels)
            wf_out.setsampwidth(2)
            wf_out.setframerate(sample_rate)
            wf_out.writeframes(pcm_int16.tobytes())

        n_samples = len(pcm_int16) // n_channels
        return n_samples / float(sample_rate)


def prepare_custom_audio_wav(src_audio: Path, final_wav: Path) -> float:
    """Convert a user-provided audio clip (WAV/MP3/M4A/etc.) into mastered 44.1kHz stereo WAV."""
    return _master_audio_file(src_audio, final_wav, af_prefix="highpass=f=60")


def generate_ceo_speech_wav(name: str, company: str, voice: VoiceConfig, final_wav: Path) -> float:
    """Synthesize "Hi, I'm {name}. Welcome to {company}." and master to 44.1kHz stereo WAV.

    Returns total duration in seconds (including 0.35s lead-in and 0.65s trailing pause).
    """
    final_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        raw_wav = Path(tmpdir) / "raw_tts.wav"
        _synthesize_winrt_wav(
            text_part1=f"Hi, I'm {name}.",
            text_part2=f"Welcome to {company}.",
            voice=voice,
            raw_wav=raw_wav,
        )
        formant_mode = "preserved" if voice.preserve_formant else "shifted"
        return _master_audio_file(
            raw_wav,
            final_wav,
            af_prefix=f"highpass=f=75,rubberband=pitch={voice.pitch:.3f}:formant={formant_mode}",
        )


def extract_viseme_track(wav_path: Path, fps: int = 30) -> tuple[np.ndarray, np.ndarray, float]:
    """Analyze a WAV file into per-frame (mouth_open, mouth_wide) arrays and duration."""
    with wave.open(str(wav_path), "rb") as wf:
        n_channels = wf.getnchannels()
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels > 1:
        samples = samples.reshape(-1, n_channels).mean(axis=1)

    duration = len(samples) / float(sr)
    total_video_frames = max(1, int(round(duration * fps)))

    win_len = int(sr * 0.046)  # 46ms analysis window centered at each video frame
    half_win = win_len // 2
    window = np.hanning(win_len).astype(np.float32)
    freqs = np.fft.rfftfreq(win_len, d=1.0 / sr)

    vowel_mask = (freqs >= 220.0) & (freqs <= 1350.0)
    low_f_mask = (freqs >= 220.0) & (freqs <= 750.0)
    high_f_mask = (freqs >= 1100.0) & (freqs <= 3600.0)

    raw_energy = np.zeros(total_video_frames, dtype=np.float32)
    raw_wide = np.zeros(total_video_frames, dtype=np.float32)

    for i in range(total_video_frames):
        center = int((i + 0.5) * sr / fps)
        s0 = center - half_win
        s1 = s0 + win_len
        if s0 < 0 or s1 > len(samples):
            chunk = np.zeros(win_len, dtype=np.float32)
            src_0 = max(0, s0)
            src_1 = min(len(samples), s1)
            if src_1 > src_0:
                chunk[(src_0 - s0) : (src_1 - s0)] = samples[src_0:src_1]
        else:
            chunk = samples[s0:s1]

        spec = np.abs(np.fft.rfft(chunk * window))
        e_vowel = float(np.sqrt(np.mean(spec[vowel_mask] ** 2)))
        e_low = float(np.sqrt(np.mean(spec[low_f_mask] ** 2))) + 1e-6
        e_high = float(np.sqrt(np.mean(spec[high_f_mask] ** 2))) + 1e-6

        raw_energy[i] = e_vowel
        ratio = (e_high / e_low) - 0.58
        raw_wide[i] = np.clip(ratio * 0.36, -0.25, 0.25)

    # Normalize vowel energy robustly against utterance speech level
    active = raw_energy[raw_energy > 0.005]
    ref_level = float(np.percentile(active, 92)) if active.size > 0 else 1.0
    norm_open = np.clip((raw_energy / max(ref_level, 1e-5)) - 0.06, 0.0, 1.0)
    # Soft S-curve boost for clear lip articulation on moderate syllables
    norm_open = np.power(norm_open, 0.78)

    # Asymmetric exponential attack / release envelope smoothing (smooth jaw dynamics)
    mouth_open = np.zeros_like(norm_open)
    mouth_wide = np.zeros_like(raw_wide)
    prev_o = 0.0
    prev_w = 0.0
    for i in range(total_video_frames):
        target_o = float(norm_open[i])
        alpha_o = 0.62 if target_o > prev_o else 0.34
        prev_o = prev_o + alpha_o * (target_o - prev_o)
        if prev_o < 0.025 and target_o < 0.02:
            prev_o = 0.0
        mouth_open[i] = prev_o

        target_w = float(raw_wide[i]) if prev_o > 0.05 else 0.0
        prev_w = prev_w + 0.38 * (target_w - prev_w)
        mouth_wide[i] = prev_w

    return mouth_open, mouth_wide, duration
