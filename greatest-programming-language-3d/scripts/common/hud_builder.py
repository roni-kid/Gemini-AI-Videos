"""Stylized in-world 3D/HUD meme callouts, character nameplates, and .srt subtitle exporter."""
import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")


def create_3d_hud_callout(
    name,
    title_text,
    subtitle_text="",
    location=(0, 0, 2.5),
    accent_rgb=(0.15, 0.85, 1.0),
    scale=1.0,
    collection=None,
    rot_deg=(90, 0, 0),
):
    """Create a sleek translucent sci-fi 3D glass HUD plate with glowing border & crisp 3D text."""
    import bpy
    from mathutils import Vector, Euler
    from scripts.common.materials import make_emissive_material, make_hologram_material, make_matte_material

    col = collection or bpy.context.scene.collection
    parent = bpy.data.objects.new(f"HUD_{name}", None)
    parent.empty_display_type = 'PLAIN_AXES'
    parent.location = Vector(location)
    parent.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    parent.scale = (scale, scale, scale)
    col.objects.link(parent)

    width = max(1.6, len(title_text) * 0.145 + 0.5)
    height = 0.62 if subtitle_text else 0.42

    # Dark translucent backing plate
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    plate = bpy.context.active_object
    plate.name = f"HUD_{name}_Plate"
    plate.scale = (width, height, 0.015)
    plate.data.materials.append(make_hologram_material(f"HUD_BG_{name}", (0.04, 0.08, 0.14), strength=0.6, alpha=0.72))
    plate.parent = parent
    for c in list(plate.users_collection):
        c.objects.unlink(plate)
    col.objects.link(plate)

    # Top & bottom glowing trim bars
    border_mat = make_emissive_material(f"HUD_Border_{name}", accent_rgb, strength=6.0)
    for tag, y_off in [("Top", height * 0.5), ("Bot", -height * 0.5)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, y_off, 0.012))
        bar = bpy.context.active_object
        bar.name = f"HUD_{name}_{tag}"
        bar.scale = (width + 0.04, 0.025, 0.022)
        bar.data.materials.append(border_mat)
        bar.parent = parent
        for c in list(bar.users_collection):
            c.objects.unlink(bar)
        col.objects.link(bar)

    # Primary 3D text
    text_mat = make_emissive_material(f"HUD_Text_{name}", (0.96, 0.98, 1.0), strength=4.2)
    bpy.ops.object.text_add(location=(0, 0.07 if subtitle_text else 0.0, 0.022))
    t1 = bpy.context.active_object
    t1.name = f"HUD_{name}_Title"
    t1.data.body = title_text
    t1.data.size = 0.22
    t1.data.extrude = 0.008
    t1.data.align_x = 'CENTER'
    t1.data.align_y = 'CENTER'
    t1.data.materials.append(text_mat)
    t1.parent = parent
    for c in list(t1.users_collection):
        c.objects.unlink(t1)
    col.objects.link(t1)

    if subtitle_text:
        bpy.ops.object.text_add(location=(0, -0.14, 0.022))
        t2 = bpy.context.active_object
        t2.name = f"HUD_{name}_Sub"
        t2.data.body = subtitle_text
        t2.data.size = 0.12
        t2.data.extrude = 0.005
        t2.data.align_x = 'CENTER'
        t2.data.align_y = 'CENTER'
        t2.data.materials.append(border_mat)
        t2.parent = parent
        for c in list(t2.users_collection):
            c.objects.unlink(t2)
        col.objects.link(t2)

    return parent


def _fmt_srt_time(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def export_srt_from_manifest(manifest_path=None, out_srt_path=None, durations_map=None):
    """Export clean toggleable .srt subtitles from voice_casting_manifest.json."""
    mp = Path(manifest_path or (ROOT / "docs" / "voice_casting_manifest.json"))
    op = Path(out_srt_path or (ROOT / "exports" / "The_Greatest_Programming_Language.srt"))
    op.parent.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(mp.read_text(encoding="utf-8"))

    role_labels = {
        "narrator": "NARRATOR",
        "announcer": "ANNOUNCER",
        "python": "PYTHON",
        "cpp": "C++",
        "javascript": "JAVASCRIPT",
        "java": "JAVA",
        "csharp": "C#",
        "rust": "RUST",
        "c_lang": "C",
        "go_lang": "GO",
        "typescript": "TYPESCRIPT",
        "html": "HTML",
        "assembly": "ASSEMBLY",
    }

    blocks = []
    for idx, line in enumerate(manifest["lines"], start=1):
        start = float(line["start_s"])
        key = f"{line['id']}_{line['role']}"
        if durations_map and key in durations_map:
            dur = float(durations_map[key])
        else:
            # Estimate speaking duration cleanly (~14 chars/sec, min 1.2s)
            dur = max(1.2, min(8.0, len(line["text"]) / 14.0))
        end = start + dur
        speaker = role_labels.get(line["role"], line["role"].upper())
        blocks.append(f"{idx}\n{_fmt_srt_time(start)} --> {_fmt_srt_time(end)}\n[{speaker}] {line['text']}\n")

    op.write_text("\n".join(blocks), encoding="utf-8")
    return op
