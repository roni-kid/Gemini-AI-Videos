"""Shared project configuration, paths, palettes, and scene timing constants."""
from pathlib import Path

PROJECT_ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")

ASSETS_DIR = PROJECT_ROOT / "assets"
CHARACTERS_DIR = ASSETS_DIR / "characters"
TURNAROUNDS_DIR = CHARACTERS_DIR / "turnarounds"
ENVIRONMENTS_DIR = ASSETS_DIR / "environments"
TEXTURES_DIR = ASSETS_DIR / "textures"
AUDIO_ORIGINALS_DIR = ASSETS_DIR / "audio_originals"

AUDIO_DIR = PROJECT_ROOT / "audio"
MUSIC_DIR = AUDIO_DIR / "music"
SFX_DIR = AUDIO_DIR / "sfx"
VOICEOVERS_DIR = AUDIO_DIR / "voiceovers"

SCENES_DIR = PROJECT_ROOT / "scenes"
RENDERS_DIR = PROJECT_ROOT / "renders"
PREVIEWS_DIR = RENDERS_DIR / "previews"
SCENE_RENDERS_DIR = RENDERS_DIR / "scenes"
EXPORTS_DIR = PROJECT_ROOT / "exports"
DOCS_DIR = PROJECT_ROOT / "docs"

FPS = 24
RES_X = 1920
RES_Y = 1080
TOTAL_DURATION_SEC = 345  # 5:45
TOTAL_FRAMES = TOTAL_DURATION_SEC * FPS  # 8280 frames

# Scene timing map (matches brief's 0:00 - 5:45 timestamps)
SCENES = {
    "scene_01": {"title": "The Legend",               "start_s": 0,   "end_s": 30,  "frames": 30 * FPS},
    "scene_02": {"title": "The Arrival",              "start_s": 30,  "end_s": 75,  "frames": 45 * FPS},
    "scene_03": {"title": "The Announcement",         "start_s": 75,  "end_s": 95,  "frames": 20 * FPS},
    "scene_04": {"title": "The Speed Trial",          "start_s": 95,  "end_s": 125, "frames": 30 * FPS},
    "scene_05": {"title": "The Memory Forest",        "start_s": 125, "end_s": 160, "frames": 35 * FPS},
    "scene_06": {"title": "The AI Storm",             "start_s": 160, "end_s": 190, "frames": 30 * FPS},
    "scene_07": {"title": "The Betrayal & Alliance",  "start_s": 190, "end_s": 225, "frames": 35 * FPS},
    "scene_08": {"title": "The Final Climb",          "start_s": 225, "end_s": 270, "frames": 45 * FPS},
    "scene_09": {"title": "The Summit",               "start_s": 270, "end_s": 300, "frames": 30 * FPS},
    "scene_10": {"title": "The Twist",                "start_s": 300, "end_s": 330, "frames": 30 * FPS},
    "scene_11": {"title": "The Final Shot",           "start_s": 330, "end_s": 345, "frames": 15 * FPS},
}

# Character color palettes (linear-friendly sRGB tuples -> converted in materials.py)
CHARACTER_PALETTES = {
    "python": {
        "name": "Python",
        "primary": (0.14, 0.42, 0.78),      # Python Blue
        "secondary": (0.98, 0.80, 0.16),    # Python Yellow
        "accent": (0.10, 0.85, 1.00),       # Cyan glow
        "undersuit": (0.07, 0.10, 0.15),
        "skin": (0.86, 0.72, 0.62),
        "eye_color": (0.20, 0.82, 1.00),
        "height": 1.82,
    },
    "cpp": {
        "name": "C++",
        "primary": (0.06, 0.28, 0.68),      # Deep Metallic Blue
        "secondary": (0.68, 0.76, 0.88),    # Titanium Chrome
        "accent": (0.25, 0.65, 1.00),       # Electric Cobalt glow
        "undersuit": (0.06, 0.08, 0.12),
        "skin": (0.82, 0.68, 0.58),
        "eye_color": (0.35, 0.75, 1.00),
        "height": 2.04,
    },
    "javascript": {
        "name": "JavaScript",
        "primary": (0.97, 0.84, 0.12),      # JS Yellow
        "secondary": (0.98, 0.46, 0.08),    # Street-fighter Orange
        "accent": (1.00, 0.92, 0.30),       # Electric Spark glow
        "undersuit": (0.10, 0.10, 0.12),
        "skin": (0.88, 0.70, 0.56),
        "eye_color": (1.00, 0.78, 0.10),
        "height": 1.76,
    },
    "java": {
        "name": "Java",
        "primary": (0.76, 0.16, 0.12),      # Crimson Knight Armor
        "secondary": (0.92, 0.48, 0.14),    # Burnished Copper/Orange
        "accent": (1.00, 0.52, 0.12),       # Coffee Reactor Flame
        "undersuit": (0.12, 0.09, 0.09),
        "skin": (0.78, 0.64, 0.54),
        "eye_color": (1.00, 0.60, 0.18),
        "height": 1.94,
    },
    "csharp": {
        "name": "C#",
        "primary": (0.44, 0.16, 0.76),      # Royal Violet Armor
        "secondary": (0.78, 0.76, 0.86),    # Platinum Silver
        "accent": (0.76, 0.38, 1.00),       # Holographic Magenta-Violet
        "undersuit": (0.08, 0.06, 0.13),
        "skin": (0.85, 0.73, 0.65),
        "eye_color": (0.80, 0.45, 1.00),
        "height": 1.88,
    },
    "rust": {
        "name": "Rust",
        "primary": (0.80, 0.30, 0.09),      # Burnt Rust Orange
        "secondary": (0.28, 0.25, 0.24),    # Heavy Cast Iron
        "accent": (1.00, 0.55, 0.15),       # Safety Amber Glow
        "undersuit": (0.10, 0.09, 0.09),
        "skin": (0.80, 0.66, 0.56),
        "eye_color": (1.00, 0.62, 0.18),
        "height": 1.96,
    },
    "c_lang": {
        "name": "C",
        "primary": (0.14, 0.46, 0.26),      # Minimalist Cyber Green
        "secondary": (0.58, 0.64, 0.56),    # Brushed Sage Titanium
        "accent": (0.22, 1.00, 0.48),       # Terminal Phosphor Green
        "undersuit": (0.08, 0.11, 0.09),
        "skin": (0.82, 0.72, 0.64),
        "eye_color": (0.30, 1.00, 0.55),
        "height": 1.74,
    },
    "go_lang": {
        "name": "Go",
        "primary": (0.04, 0.68, 0.85),      # Gopher Cyan
        "secondary": (0.90, 0.96, 0.99),    # Aerodynamic Ceramic White
        "accent": (0.18, 0.96, 1.00),       # Propulsion Cyan Glow
        "undersuit": (0.06, 0.13, 0.17),
        "skin": (0.87, 0.74, 0.64),
        "eye_color": (0.15, 0.95, 1.00),
        "height": 1.78,
    },
    # Cameo characters
    "typescript": {
        "name": "TypeScript",
        "primary": (0.18, 0.47, 0.78),      # TS Blue
        "secondary": (0.94, 0.96, 0.98),    # Clean White Trim
        "accent": (0.35, 0.78, 1.00),       # Type-Check Cyan
        "undersuit": (0.07, 0.10, 0.16),
        "skin": (0.86, 0.72, 0.62),
        "eye_color": (0.30, 0.80, 1.00),
        "height": 1.75,
    },
    "html": {
        "name": "HTML",
        "primary": (0.90, 0.30, 0.14),      # HTML5 Orange
        "secondary": (0.95, 0.95, 0.95),    # Tag White
        "accent": (1.00, 0.48, 0.22),       # Markup Orange
        "undersuit": (0.14, 0.12, 0.12),
        "skin": (0.88, 0.74, 0.63),
        "eye_color": (1.00, 0.55, 0.25),
        "height": 1.56,
    },
    "assembly": {
        "name": "Assembly",
        "primary": (0.22, 0.24, 0.26),      # Ancient Monolith Basalt
        "secondary": (0.48, 0.44, 0.36),    # Weathered Bronze
        "accent": (0.95, 0.72, 0.20),       # Ancient Gold Runes
        "undersuit": (0.08, 0.08, 0.09),
        "skin": (0.32, 0.34, 0.36),         # Living Stone
        "eye_color": (1.00, 0.80, 0.25),
        "height": 2.35,
    },
}
