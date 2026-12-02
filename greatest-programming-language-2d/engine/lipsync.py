"""Lip-sync envelope & vowel-viseme reader for audio/voiceovers/lipsync.json."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from engine.config import DOCS_DIR, FPS, VOICEOVERS_DIR, normalize_character_id


@dataclass(frozen=True)
class LipSyncSample:
    """Instantaneous mouth & dialogue telemetry for a character at a given timestamp."""

    mouth_open: float = 0.0
    mouth_shape: str = "neutral"
    energy: float = 0.0
    is_speaking: bool = False
    line_id: str = ""
    text: str = ""
    callout_text: str = ""
    speaker_label: str = ""
    line_progress: float = 0.0


@dataclass
class _LineEntry:
    line_id: str
    scene_id: str
    role: str
    start_s: float
    end_s: float
    scene_offset_s: float
    fps: int
    text: str
    callout_text: str
    speaker_label: str
    frames: List[float] = field(default_factory=list)
    visemes: List[Dict[str, float]] = field(default_factory=list)


def _normalize_role(role: str) -> str:
    r = role.strip().lower()
    if r in ("narrator", "announcer"):
        return r
    try:
        return normalize_character_id(r)
    except KeyError:
        return r


class LipSyncEngine:
    """Loads audio/voiceovers/lipsync.json (and docs/voice_manifest.json metadata) for 30fps sync."""

    def __init__(
        self,
        lipsync_path: Optional[Path] = None,
        manifest_path: Optional[Path] = None,
    ) -> None:
        self.lipsync_path = lipsync_path or (VOICEOVERS_DIR / "lipsync.json")
        self.manifest_path = manifest_path or (DOCS_DIR / "voice_manifest.json")
        self._lines: List[_LineEntry] = []
        self._by_scene: Dict[str, List[_LineEntry]] = {}
        self.reload()

    def reload(self) -> None:
        self._lines.clear()
        self._by_scene.clear()

        manifest_meta: Dict[str, dict] = {}
        if self.manifest_path.is_file():
            try:
                mdata = json.loads(self.manifest_path.read_text(encoding="utf-8"))
                for item in mdata.get("lines", []):
                    manifest_meta[item["line_id"]] = item
            except Exception:
                manifest_meta = {}

        if self.lipsync_path.is_file():
            try:
                ldata = json.loads(self.lipsync_path.read_text(encoding="utf-8"))
                pairs: List[tuple[str, dict]] = []
                if isinstance(ldata, list):
                    for item in ldata:
                        if isinstance(item, dict):
                            lid = str(item.get("line_id") or item.get("id") or "")
                            pairs.append((lid, item))
                elif isinstance(ldata, dict):
                    if isinstance(ldata.get("lines"), list):
                        for item in ldata["lines"]:
                            if isinstance(item, dict):
                                lid = str(item.get("line_id") or item.get("id") or "")
                                pairs.append((lid, item))
                    elif isinstance(ldata.get("lines"), dict):
                        for k, item in ldata["lines"].items():
                            if isinstance(item, dict):
                                pairs.append((str(item.get("line_id") or item.get("id") or k), item))
                    else:
                        # Top-level dict keyed by line_id: {"S01_L01": {"duration_s": ..., "amplitude": [...], "visemes": [...]}}
                        for k, item in ldata.items():
                            if isinstance(item, dict):
                                pairs.append((str(item.get("line_id") or item.get("id") or k), item))

                for lid, item in pairs:
                    meta = manifest_meta.get(lid, {})
                    role = _normalize_role(str(item.get("role") or meta.get("role", "")))
                    scene_id = str(item.get("scene_id") or meta.get("scene_id", ""))
                    start_s = float(item.get("start_s", meta.get("start_s", 0.0)))
                    dur_s = float(item.get("duration_s", meta.get("max_duration_s", 2.0)))
                    end_s = float(item.get("end_s", start_s + dur_s))
                    scene_off = float(item.get("scene_offset_s", meta.get("scene_offset_s", start_s)))
                    fps = int(item.get("fps", FPS))

                    frames_raw = item.get("amplitude")
                    if frames_raw is None:
                        frames_raw = item.get("envelope")
                    if frames_raw is None:
                        frames_raw = item.get("frames")
                    if frames_raw is None:
                        frames_raw = item.get("mouth_open")
                    frames = [float(v) for v in frames_raw] if isinstance(frames_raw, list) else []

                    vis_raw = item.get("visemes", [])
                    visemes = [v for v in vis_raw if isinstance(v, dict)] if isinstance(vis_raw, list) else []

                    callout = meta.get("hud_callout", {})
                    text = str(item.get("text") or meta.get("text", ""))
                    entry = _LineEntry(
                        line_id=lid,
                        scene_id=scene_id,
                        role=role,
                        start_s=start_s,
                        end_s=end_s,
                        scene_offset_s=scene_off,
                        fps=fps,
                        text=text,
                        callout_text=str(callout.get("callout_text", text)),
                        speaker_label=str(callout.get("speaker_label", role.upper())),
                        frames=frames,
                        visemes=visemes,
                    )
                    self._add_entry(entry)

                if self._lines:
                    return
            except Exception:
                pass

        # Fallback: construct entries from voice_manifest.json if lipsync.json isn't generated yet
        for lid, meta in manifest_meta.items():
            role = _normalize_role(meta.get("role", ""))
            callout = meta.get("hud_callout", {})
            start_s = float(meta.get("start_s", 0.0))
            end_s = float(meta.get("end_s", start_s + float(meta.get("max_duration_s", 2.0))))
            entry = _LineEntry(
                line_id=lid,
                scene_id=str(meta.get("scene_id", "")),
                role=role,
                start_s=start_s,
                end_s=end_s,
                scene_offset_s=float(meta.get("scene_offset_s", start_s)),
                fps=FPS,
                text=str(meta.get("text", "")),
                callout_text=str(callout.get("callout_text", meta.get("text", ""))),
                speaker_label=str(callout.get("speaker_label", role.upper())),
                frames=[],
                visemes=[],
            )
            self._add_entry(entry)

    def _add_entry(self, entry: _LineEntry) -> None:
        self._lines.append(entry)
        self._by_scene.setdefault(entry.scene_id, []).append(entry)

    @staticmethod
    def _procedural_syllable_open(local_t: float, duration_s: float) -> float:
        if duration_s <= 0.05:
            return 0.0
        env = math.sin(min(1.0, local_t / 0.12) * math.pi * 0.5) * math.sin(
            min(1.0, (duration_s - local_t) / 0.14) * math.pi * 0.5
        )
        syllable = 0.45 + 0.55 * abs(math.sin(local_t * 14.5) * math.cos(local_t * 5.2))
        return max(0.0, min(1.0, env * syllable))

    def sample(
        self,
        role: str,
        time_s: float,
        scene_id: Optional[str] = None,
    ) -> LipSyncSample:
        """Return mouth openness, viseme shape, and dialogue info at time_s."""
        norm_role = _normalize_role(role)
        candidates = self._by_scene.get(scene_id, []) if scene_id else self._lines

        for entry in candidates:
            if entry.role != norm_role:
                continue
            t0 = entry.scene_offset_s if scene_id else entry.start_s
            dur = max(0.1, entry.end_s - entry.start_s)
            t1 = t0 + dur
            if t0 <= time_s <= t1:
                local_t = time_s - t0
                idx = max(0, int(local_t * entry.fps))
                if entry.frames:
                    f_idx = min(len(entry.frames) - 1, idx)
                    openness = max(0.0, min(1.0, entry.frames[f_idx]))
                else:
                    openness = self._procedural_syllable_open(local_t, dur)

                # Derive mouth shape from visemes if present, else amplitude thresholds
                shape = "neutral"
                if entry.visemes:
                    v_idx = min(len(entry.visemes) - 1, idx)
                    vis = entry.visemes[v_idx]
                    v_open = float(vis.get("open", openness))
                    v_a = float(vis.get("A", 0.0))
                    v_e = float(vis.get("E", 0.0))
                    v_o = float(vis.get("O", 0.0))
                    openness = max(openness, v_open)
                    if openness <= 0.08:
                        shape = "neutral"
                    elif v_o > max(v_a, v_e) and v_o > 0.2:
                        shape = "o"
                    elif v_a >= v_e and openness > 0.52:
                        shape = "wide"
                    else:
                        shape = "open"
                else:
                    if openness > 0.65:
                        shape = "wide"
                    elif openness > 0.28:
                        shape = "open"
                    elif openness > 0.08:
                        shape = "o"

                return LipSyncSample(
                    mouth_open=openness,
                    mouth_shape=shape,
                    energy=openness,
                    is_speaking=True,
                    line_id=entry.line_id,
                    text=entry.text,
                    callout_text=entry.callout_text,
                    speaker_label=entry.speaker_label,
                    line_progress=local_t / dur,
                )

        return LipSyncSample()

    def active_scene_lines(self, scene_id: str, scene_time_s: float) -> List[Tuple[str, LipSyncSample]]:
        """Return all active speakers and their LipSyncSamples at scene_time_s."""
        out: List[Tuple[str, LipSyncSample]] = []
        seen_roles = set()
        for entry in self._by_scene.get(scene_id, []):
            if entry.role in seen_roles:
                continue
            s = self.sample(entry.role, scene_time_s, scene_id=scene_id)
            if s.is_speaking:
                seen_roles.add(entry.role)
                out.append((entry.role, s))
        return out
