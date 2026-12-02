"""Global engine configuration, dimensions, and character specifications."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Tuple

# Video & timing defaults
WIDTH: int = 1920
HEIGHT: int = 1080
RESOLUTION: Tuple[int, int] = (WIDTH, HEIGHT)
FPS: int = 30
FRAME_DURATION: float = 1.0 / FPS

# Directory structure
ENGINE_DIR: Path = Path(__file__).resolve().parent
ROOT_DIR: Path = ENGINE_DIR.parent
ASSETS_DIR: Path = ROOT_DIR / "assets"
SVG_DIR: Path = ASSETS_DIR / "svg"
AUDIO_DIR: Path = ROOT_DIR / "audio"
VOICEOVERS_DIR: Path = AUDIO_DIR / "voiceovers"
DOCS_DIR: Path = ROOT_DIR / "docs"
RENDERS_DIR: Path = ROOT_DIR / "renders"
PREVIEWS_DIR: Path = RENDERS_DIR / "previews"
SCENES_RENDER_DIR: Path = RENDERS_DIR / "scenes"
FINAL_RENDER_DIR: Path = RENDERS_DIR / "final"

RGB = Tuple[int, int, int]
RGBA = Tuple[int, int, int, int]


@dataclass(frozen=True)
class CharacterSpec:
    """Visual, proportional, and equipment specification for a stickman character."""

    id: str
    display_name: str
    primary_color: RGB
    secondary_color: RGB
    glow_color: RGB
    eye_color: RGB
    core_color: RGB = (18, 22, 32)
    outline_color: RGB = (240, 248, 255)
    emblem_name: str = ""
    weapon_name: str = ""
    offhand_name: str = ""
    height_scale: float = 1.0
    limb_thickness_scale: float = 1.0
    torso_width_scale: float = 1.0
    shoulder_width_scale: float = 1.0
    head_scale: float = 1.0
    hunch_angle: float = 0.0  # Positive leans upper torso forward (e.g. elder C)
    has_armor_plates: bool = False
    has_heavy_gauntlets: bool = False
    has_holo_gauntlet: bool = False
    has_utility_belt: bool = False
    has_propulsion_boots: bool = False
    has_electric_aura: bool = False
    has_energy_core: bool = False
    has_cape: bool = False
    is_elder: bool = False
    is_assembly: bool = False
    tagline: str = ""
    badge_title: str = ""
    extra: Dict[str, str] = field(default_factory=dict)


CHARACTER_SPECS: Dict[str, CharacterSpec] = {
    "python": CharacterSpec(
        id="python",
        display_name="PYTHON",
        primary_color=(55, 138, 212),
        secondary_color=(255, 212, 59),
        glow_color=(90, 195, 255),
        eye_color=(255, 230, 110),
        core_color=(24, 52, 88),
        emblem_name="python",
        weapon_name="python_drone",
        height_scale=1.0,
        limb_thickness_scale=0.98,
        torso_width_scale=1.0,
        shoulder_width_scale=1.0,
        has_utility_belt=True,
        tagline="Batteries Included",
        badge_title="THE VERSATILE ARCHITECT",
    ),
    "cpp": CharacterSpec(
        id="cpp",
        display_name="C++",
        primary_color=(28, 128, 235),
        secondary_color=(110, 210, 255),
        glow_color=(45, 165, 255),
        eye_color=(180, 240, 255),
        core_color=(14, 42, 84),
        emblem_name="cpp",
        weapon_name="cpp_gauntlet",
        offhand_name="cpp_gauntlet",
        height_scale=1.07,
        limb_thickness_scale=1.45,
        torso_width_scale=1.42,
        shoulder_width_scale=1.38,
        head_scale=0.96,
        has_armor_plates=True,
        has_heavy_gauntlets=True,
        tagline="Zero-Overhead Power",
        badge_title="THE PERFORMANCE TITAN",
    ),
    "javascript": CharacterSpec(
        id="javascript",
        display_name="JAVASCRIPT",
        primary_color=(247, 223, 30),
        secondary_color=(255, 138, 20),
        glow_color=(255, 210, 55),
        eye_color=(255, 250, 190),
        core_color=(58, 42, 10),
        emblem_name="javascript",
        height_scale=0.98,
        limb_thickness_scale=0.94,
        torso_width_scale=0.96,
        shoulder_width_scale=0.98,
        head_scale=1.03,
        has_electric_aura=True,
        tagline="Async Chaos",
        badge_title="THE WEB TRICKSTER",
    ),
    "java": CharacterSpec(
        id="java",
        display_name="JAVA",
        primary_color=(230, 72, 38),
        secondary_color=(255, 158, 44),
        glow_color=(255, 115, 50),
        eye_color=(255, 220, 140),
        core_color=(62, 20, 16),
        emblem_name="java",
        weapon_name="java_sword",
        height_scale=1.04,
        limb_thickness_scale=1.08,
        torso_width_scale=1.10,
        shoulder_width_scale=1.14,
        has_energy_core=True,
        has_armor_plates=True,
        has_cape=True,
        tagline="Write Once, Run Anywhere",
        badge_title="THE ENTERPRISE KNIGHT",
    ),
    "csharp": CharacterSpec(
        id="csharp",
        display_name="C#",
        primary_color=(168, 78, 232),
        secondary_color=(220, 150, 255),
        glow_color=(195, 110, 255),
        eye_color=(235, 195, 255),
        core_color=(42, 18, 66),
        emblem_name="csharp",
        weapon_name="csharp_blade",
        offhand_name="csharp_gauntlet",
        height_scale=1.02,
        limb_thickness_scale=1.02,
        torso_width_scale=1.04,
        shoulder_width_scale=1.06,
        has_holo_gauntlet=True,
        tagline="Precision & Elegance",
        badge_title="THE TACTICAL DUELIST",
    ),
    "rust": CharacterSpec(
        id="rust",
        display_name="RUST",
        primary_color=(226, 86, 40),
        secondary_color=(96, 108, 122),
        glow_color=(255, 124, 64),
        eye_color=(255, 210, 150),
        core_color=(42, 46, 54),
        emblem_name="rust",
        offhand_name="rust_shield",
        height_scale=1.03,
        limb_thickness_scale=1.22,
        torso_width_scale=1.22,
        shoulder_width_scale=1.20,
        has_armor_plates=True,
        tagline="Fearless Concurrency",
        badge_title="THE MEMORY GUARDIAN",
    ),
    "c": CharacterSpec(
        id="c",
        display_name="C",
        primary_color=(46, 204, 113),
        secondary_color=(148, 245, 182),
        glow_color=(72, 238, 142),
        eye_color=(190, 255, 215),
        core_color=(16, 54, 34),
        emblem_name="c_lang",
        weapon_name="c_staff",
        height_scale=0.96,
        limb_thickness_scale=0.95,
        torso_width_scale=1.02,
        shoulder_width_scale=0.98,
        head_scale=1.02,
        hunch_angle=16.0,
        is_elder=True,
        tagline="Close to the Metal",
        badge_title="THE ANCIENT ORIGIN",
    ),
    "go": CharacterSpec(
        id="go",
        display_name="GO",
        primary_color=(0, 188, 224),
        secondary_color=(128, 242, 255),
        glow_color=(40, 228, 255),
        eye_color=(210, 252, 255),
        core_color=(12, 48, 66),
        emblem_name="go_lang",
        weapon_name="go_boots",
        height_scale=0.99,
        limb_thickness_scale=0.88,
        torso_width_scale=0.92,
        shoulder_width_scale=0.95,
        has_propulsion_boots=True,
        tagline="Concurrent Velocity",
        badge_title="THE GOROUTINE SPRINTER",
    ),
    "assembly": CharacterSpec(
        id="assembly",
        display_name="ASSEMBLY",
        primary_color=(14, 14, 18),
        secondary_color=(218, 178, 72),
        glow_color=(240, 198, 86),
        eye_color=(255, 216, 98),
        core_color=(6, 6, 10),
        outline_color=(230, 190, 82),
        emblem_name="assembly",
        height_scale=1.10,
        limb_thickness_scale=1.08,
        torso_width_scale=1.12,
        shoulder_width_scale=1.16,
        head_scale=1.0,
        is_assembly=True,
        tagline="Bare Metal Sovereign",
        badge_title="THE FIRST INSTRUCTION",
    ),
}

_CHAR_ALIASES: Dict[str, str] = {
    "py": "python",
    "python": "python",
    "c++": "cpp",
    "cpp": "cpp",
    "js": "javascript",
    "javascript": "javascript",
    "java": "java",
    "c#": "csharp",
    "csharp": "csharp",
    "cs": "csharp",
    "rust": "rust",
    "rs": "rust",
    "c": "c",
    "c_lang": "c",
    "go": "go",
    "golang": "go",
    "go_lang": "go",
    "asm": "assembly",
    "assembly": "assembly",
}

MAIN_CAST_IDS: Tuple[str, ...] = (
    "python",
    "cpp",
    "javascript",
    "java",
    "csharp",
    "rust",
    "c",
    "go",
)


def normalize_character_id(char_id: str) -> str:
    """Normalize character aliases (e.g. 'C++', 'JS', 'C#') to canonical keys."""
    key = char_id.strip().lower()
    if key in _CHAR_ALIASES:
        return _CHAR_ALIASES[key]
    if key in CHARACTER_SPECS:
        return key
    raise KeyError(f"Unknown character id: {char_id!r}")


def get_character_spec(char_id: str) -> CharacterSpec:
    """Return the CharacterSpec for any canonical name or alias."""
    return CHARACTER_SPECS[normalize_character_id(char_id)]
