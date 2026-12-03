"""High-craft procedural 3D stylized cyber-humanoid character builder for Blender 5.3.

Features sculpted V-tapered superhero armor, contoured organic limbs, expressive animated faces
with glossy multi-part eyes, articulated brows, lip-sync shape keys, and iconic signature gear.
"""
import bpy
import bmesh
import math
from mathutils import Vector, Euler

from scripts.common.config import CHARACTER_PALETTES
from scripts.common.materials import (
    make_armor_material,
    make_undersuit_material,
    make_skin_material,
    make_emissive_material,
    make_hologram_material,
    make_eye_material,
    make_matte_material,
)
from scripts.common.rig_utils import create_humanoid_armature, parent_to_bone, apply_hero_idle_pose


def _link(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _smooth(obj, bevel_w=0.0, subdiv=0):
    if obj.type != 'MESH':
        return obj
    for p in obj.data.polygons:
        p.use_smooth = True
    if bevel_w > 0.0:
        bev = obj.modifiers.new("Bevel", 'BEVEL')
        bev.width = bevel_w
        bev.segments = 2
        bev.limit_method = 'ANGLE'
    if subdiv > 0:
        sub = obj.modifiers.new("Subsurf", 'SUBSURF')
        sub.levels = subdiv
        sub.render_levels = subdiv
    return obj


def _make_sculpted_tube(name, p0, p1, r0, r1, mat, col, segs=18, scale_xy=(1.0, 1.0), bulge=0.14, flare_end=0.0):
    """Create a smooth organic tapered limb or sculpted armor shell between p0 and p1."""
    v0, v1 = Vector(p0), Vector(p1)
    axis = v1 - v0
    length = axis.length
    if length < 1e-4:
        return None
    mid = (v0 + v1) * 0.5

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = 8
    verts_rings = []
    for i in range(rings + 1):
        t = i / rings
        z = (t - 0.5) * length
        if i == 0:
            r = r0 * 0.52
        elif i == rings:
            r = r1 * (0.52 + flare_end)
        else:
            base_r = r0 * (1.0 - t) + r1 * t
            r = base_r * (1.0 + bulge * math.sin(t * math.pi))
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            x = math.cos(ang) * r * scale_xy[0]
            y = math.sin(ang) * r * scale_xy[1]
            ring.append(bm.verts.new((x, y, z)))
        verts_rings.append(ring)

    for i in range(rings):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((verts_rings[i][j], verts_rings[i][jn], verts_rings[i + 1][jn], verts_rings[i + 1][j]))
    bm.faces.new(list(reversed(verts_rings[0])))
    bm.faces.new(verts_rings[-1])
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = mid
    obj.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
    if mat:
        obj.data.materials.append(mat)
    return _smooth(obj, subdiv=1)


def _make_sculpted_cuirass(name, center, w, d, h, mat, col):
    """Build a sculpted V-tapered superhero chest armor cuirass (zero blocky cube silhouette)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    # 7 vertical lofted cross-sections from waist up to collarbone
    profile = [
        # (z_norm, rx, ry_front, ry_back, hex_sharp)
        (-0.50, 0.56, 0.55, 0.50, 0.04),
        (-0.32, 0.66, 0.68, 0.58, 0.06),
        (-0.08, 0.86, 0.88, 0.72, 0.08),
        ( 0.16, 1.02, 1.00, 0.80, 0.10),  # proud sculpted pectoral ridge
        ( 0.36, 0.96, 0.84, 0.76, 0.07),
        ( 0.50, 0.68, 0.58, 0.56, 0.04),  # collar taper
    ]
    segs = 20
    rings = []
    for zn, rx, ryf, ryb, sharp in profile:
        z = zn * h
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            ca, sa = math.cos(ang), math.sin(ang)
            x = ca * (w * 0.5) * rx
            # Front is -Y (sa < 0)
            ry = ryf if sa < 0 else ryb
            # Sculpted central chest keel on front
            keel = 1.0 + (sharp * max(0.0, -sa) ** 3)
            y = sa * (d * 0.5) * ry * keel
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(center)
    if mat:
        obj.data.materials.append(mat)
    return _smooth(obj, subdiv=1)


def _make_sculpted_pauldron(name, center, radius, sign, mat, col):
    """Build a layered curved sci-fi shoulder pauldron (arched dome + beveled outer flange)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=radius)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Flatten underside so it sits cleanly over deltoid
        if z < -radius * 0.25:
            z = -radius * 0.25 + (z + radius * 0.25) * 0.2
        # Flare slightly outward on character's outer side (+X for L, -X for R)
        if x * sign > 0:
            x *= 1.24
            z += abs(x) * 0.12
        else:
            x *= 0.80
        y *= 1.08
        v.co = Vector((x, y, z))
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(center)
    if mat:
        obj.data.materials.append(mat)
    return _smooth(obj, subdiv=1)


def _make_sculpted_boot(name, ankle_pos, s, bulk, mat_main, mat_sole, col):
    """Build a sleek futuristic hero boot with angled toe cap, ankle cuff, and glowing sole."""
    x0, y0, _ = ankle_pos
    bw = 0.062 * s * bulk ** 0.45
    bl = 0.145 * s
    bh = 0.108 * s

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Elongate toward -Y (toe) and flatten bottom at z=0
        x *= bw * (0.85 if y < -0.3 else 1.0)
        y = y * bl - 0.048 * s
        z = (z + 1.0) * 0.5 * bh
        # Slope down neatly toward toe
        if y < -0.05 * s:
            z *= max(0.45, 1.0 - (-y - 0.05 * s) * 2.2)
        v.co = Vector((x, y, max(0.014 * s, z)))
    bm.to_mesh(mesh)
    bm.free()

    boot = bpy.data.objects.new(name, mesh)
    col.objects.link(boot)
    boot.location = Vector((x0, y0, 0.0))
    boot.data.materials.append(mat_main)
    _smooth(boot, subdiv=1)

    # Sleek glowing sole plate
    sole_mesh = bpy.data.meshes.new(f"{name}_SoleMesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        x *= bw * 1.04
        y = y * (bl * 1.03) - 0.048 * s
        z = (z + 1.0) * 0.011 * s
        v.co = Vector((x, y, z))
    bm.to_mesh(sole_mesh)
    bm.free()

    sole = bpy.data.objects.new(f"{name}_Sole", sole_mesh)
    col.objects.link(sole)
    sole.location = Vector((x0, y0, 0.0))
    sole.data.materials.append(mat_sole)
    _smooth(sole)
    return boot, sole


def _make_box(name, loc, scale, rot_deg, mat, col, bevel_w=0.010):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    _link(obj, col)
    if mat:
        obj.data.materials.append(mat)
    return _smooth(obj, bevel_w=bevel_w)


def _make_sphere(name, loc, scale, mat, col, segs=24, rings=16, rot_deg=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    _link(obj, col)
    if mat:
        obj.data.materials.append(mat)
    return _smooth(obj)


def _make_cyl(name, loc, radius, depth, rot_deg, mat, col, verts=20, bevel_w=0.005):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    _link(obj, col)
    if mat:
        obj.data.materials.append(mat)
    return _smooth(obj, bevel_w=bevel_w)


def _make_torus(name, loc, major_r, minor_r, rot_deg, mat, col, major_segs=32):
    bpy.ops.mesh.primitive_torus_add(
        location=loc,
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=major_segs,
        minor_segments=12,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    _link(obj, col)
    if mat:
        obj.data.materials.append(mat)
    return _smooth(obj)


def _make_3d_text(name, text, loc, size, extrude, rot_deg, mat, col):
    bpy.ops.object.text_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.body = text
    obj.data.size = size
    obj.data.extrude = extrude
    obj.data.bevel_depth = extrude * 0.25
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    _link(obj, col)
    if mat:
        obj.data.materials.append(mat)
    return obj


def _build_stylized_head_and_face(key, arm_obj, mats, col, s, cfg):
    """Build sculpted animated head, glossy expressive eyes, articulated brows & lip-sync mouth."""
    head_bone = arm_obj.data.bones["head"]
    head_base = head_bone.head_local
    head_center = head_base + Vector((0, -0.005 * s, 0.135 * s))

    # 1. Sculpted stylized Pixar/Overwatch cranium + tapered jawline
    mesh = bpy.data.meshes.new(f"{key}_HeadMesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=0.116 * s)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        z *= 1.16
        if z < 0:
            t = min(1.0, abs(z) / (0.135 * s))
            x *= (1.0 - 0.36 * (t ** 1.35))
            if y < 0:
                y *= (1.0 - 0.10 * t)
            else:
                y *= (1.0 - 0.44 * t)
        else:
            x *= 0.96
            y *= 1.03
        # Gentle cheek & brow contour on front (-Y)
        if y < -0.04 * s and 0.004 * s < z < 0.050 * s and 0.015 * s < abs(x) < 0.072 * s:
            y += 0.011 * s * math.cos((abs(x) - 0.043 * s) / (0.029 * s) * math.pi * 0.5)
        v.co = Vector((x, y, z))
    bm.to_mesh(mesh)
    bm.free()

    head_obj = bpy.data.objects.new(f"{key}_Head", mesh)
    col.objects.link(head_obj)
    head_obj.location = head_center
    head_obj.data.materials.append(mats["skin"])
    _smooth(head_obj, subdiv=1)
    parent_to_bone(head_obj, arm_obj, "head")

    # 2. Stylized Nose
    nose = _make_sphere(
        f"{key}_Nose",
        head_center + Vector((0, -0.114 * s, -0.008 * s)),
        (0.013 * s, 0.020 * s, 0.020 * s),
        mats["skin"],
        col,
        rot_deg=(-18, 0, 0),
    )
    parent_to_bone(nose, arm_obj, "head")

    # 3. Sleek Tech Ear-Comms
    for side, sign in [("L", 1.0), ("R", -1.0)]:
        ear = _make_cyl(
            f"{key}_EarComm_{side}",
            head_center + Vector((0.110 * sign * s, 0.010 * s, 0.006 * s)),
            0.026 * s, 0.018 * s, (0, 90, 0), mats["secondary"], col, verts=16, bevel_w=0.004 * s
        )
        parent_to_bone(ear, arm_obj, "head")
        ear_glow = _make_cyl(
            f"{key}_EarGlow_{side}",
            head_center + Vector((0.120 * sign * s, 0.010 * s, 0.006 * s)),
            0.013 * s, 0.006 * s, (0, 90, 0), mats["accent"], col, verts=16, bevel_w=0.001 * s
        )
        parent_to_bone(ear_glow, arm_obj, "head")

    # 4. Expressive Multi-Part Glossy Eyes (sclera, glowing iris, deep pupil, eyelids)
    eye_scale = cfg.get("eye_scale", 1.0)
    for side, sign in [("L", 1.0), ("R", -1.0)]:
        eye_pos = head_center + Vector((0.041 * sign * s, -0.095 * s, 0.022 * s))
        sclera = _make_sphere(
            f"{key}_EyeSclera_{side}",
            eye_pos,
            (0.022 * s * eye_scale, 0.016 * s * eye_scale, 0.024 * s * eye_scale),
            mats["sclera"],
            col,
        )
        parent_to_bone(sclera, arm_obj, "head")

        iris = _make_sphere(
            f"{key}_EyeIris_{side}",
            eye_pos + Vector((0, -0.012 * s * eye_scale, 0)),
            (0.014 * s * eye_scale, 0.007 * s * eye_scale, 0.016 * s * eye_scale),
            mats["iris"],
            col,
        )
        parent_to_bone(iris, arm_obj, "head")

        pupil = _make_sphere(
            f"{key}_EyePupil_{side}",
            eye_pos + Vector((0, -0.017 * s * eye_scale, 0)),
            (0.007 * s * eye_scale, 0.005 * s * eye_scale, 0.008 * s * eye_scale),
            mats["pupil"],
            col,
        )
        parent_to_bone(pupil, arm_obj, "head")

        # Eyeliner curve
        lid = _make_box(
            f"{key}_UpperLid_{side}",
            eye_pos + Vector((0, -0.008 * s, 0.020 * s * eye_scale)),
            (0.046 * s * eye_scale, 0.020 * s, 0.007 * s),
            (0, 8 * sign, 0),
            mats["dark_accent"],
            col,
            bevel_w=0.003 * s,
        )
        parent_to_bone(lid, arm_obj, "head")

        # Articulated Eyebrow parented to brow_L / brow_R
        brow_tilt = cfg.get("brow_tilt", 0.0)
        brow = _make_box(
            f"{key}_Brow_{side}",
            eye_pos + Vector((0.002 * sign * s, -0.014 * s, 0.036 * s)),
            (0.048 * s, 0.013 * s, 0.012 * s * cfg.get("brow_thick", 1.0)),
            (0, brow_tilt * sign, -12 * sign),
            mats["hair"],
            col,
            bevel_w=0.004 * s,
        )
        parent_to_bone(brow, arm_obj, f"brow_{side}")

    # 5. Expressive Lip-Sync Mouth with 7 Shape Keys
    mouth_pos = head_center + Vector((0, -0.102 * s, -0.056 * s))
    mouth_mesh = bpy.data.meshes.new(f"{key}_MouthMesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    for v in bm.verts:
        v.co.x *= 0.036 * s
        v.co.y *= 0.010 * s
        v.co.z *= 0.009 * s
    bm.to_mesh(mouth_mesh)
    bm.free()

    mouth_obj = bpy.data.objects.new(f"{key}_Mouth", mouth_mesh)
    col.objects.link(mouth_obj)
    mouth_obj.location = mouth_pos
    mouth_obj.data.materials.append(mats["mouth_inner"])
    _smooth(mouth_obj)

    sk_basis = mouth_obj.shape_key_add(name="Basis", from_mix=False)
    shape_defs = {
        "Mouth_Open_A": (1.05, 1.0, 3.2, 0.0),
        "Mouth_Wide_E": (1.38, 1.0, 1.6, 0.004 * s),
        "Mouth_Round_O": (0.62, 1.15, 2.6, -0.002 * s),
        "Mouth_Smile": (1.32, 1.0, 1.15, 0.008 * s),
        "Mouth_Grimace": (1.20, 1.0, 1.35, -0.008 * s),
        "Mouth_Shock": (0.85, 1.1, 3.8, -0.005 * s),
    }
    for sk_name, (sx, sy, sz, dz_corners) in shape_defs.items():
        sk = mouth_obj.shape_key_add(name=sk_name, from_mix=False)
        sk.value = 0.0  # CRITICAL in Blender 5.3: default is 1.0!
        for i, v in enumerate(mouth_mesh.vertices):
            bx, by, bz = sk_basis.data[i].co
            corner_factor = min(1.0, abs(bx) / (0.036 * s))
            sk.data[i].co = Vector((bx * sx, by * sy, bz * sz + dz_corners * (corner_factor ** 2)))
    # Slight charismatic smirk by default for confident/chaotic heroes
    if key in ("python", "javascript", "csharp", "html"):
        mouth_obj.data.shape_keys.key_blocks["Mouth_Smile"].value = 0.75

    parent_to_bone(mouth_obj, arm_obj, "head")

    teeth = _make_box(
        f"{key}_Teeth",
        mouth_pos + Vector((0, -0.002 * s, 0.003 * s)),
        (0.040 * s, 0.007 * s, 0.006 * s),
        (0, 0, 0),
        mats["sclera"],
        col,
        bevel_w=0.002 * s,
    )
    parent_to_bone(teeth, arm_obj, "head")

    # 6. Hair / Open-Face Helmets (positioned cleanly above & behind face so warm skin shines!)
    hair_style = cfg["hair_style"]
    if hair_style == "sleek_swept":  # Python
        cap = _make_sphere(f"{key}_HairCap", head_center + Vector((0, 0.026 * s, 0.056 * s)), (0.122 * s, 0.122 * s, 0.098 * s), mats["hair"], col)
        parent_to_bone(cap, arm_obj, "head")
        swoop = _make_sculpted_tube(f"{key}_HairSwoop", head_center + Vector((-0.08 * s, -0.075 * s, 0.115 * s)), head_center + Vector((0.105 * s, -0.040 * s, 0.078 * s)), 0.034 * s, 0.020 * s, mats["hair"], col)
        parent_to_bone(swoop, arm_obj, "head")
        swoop2 = _make_sculpted_tube(f"{key}_HairBack", head_center + Vector((0, 0.07 * s, 0.08 * s)), head_center + Vector((0, 0.11 * s, -0.05 * s)), 0.095 * s, 0.065 * s, mats["hair"], col, scale_xy=(1.1, 0.6))
        parent_to_bone(swoop2, arm_obj, "head")
        clip = _make_box(f"{key}_HairClip", head_center + Vector((0.098 * s, -0.060 * s, 0.092 * s)), (0.044 * s, 0.012 * s, 0.012 * s), (0, -20, 25), mats["secondary"], col, bevel_w=0.002 * s)
        parent_to_bone(clip, arm_obj, "head")

    elif hair_style == "battle_crest":  # C++
        helm = _make_sphere(f"{key}_BattleHelm", head_center + Vector((0, 0.026 * s, 0.058 * s)), (0.128 * s, 0.128 * s, 0.104 * s), mats["primary"], col)
        parent_to_bone(helm, arm_obj, "head")
        crest = _make_box(f"{key}_HelmCrest", head_center + Vector((0, 0.012 * s, 0.165 * s)), (0.030 * s, 0.195 * s, 0.056 * s), (-10, 0, 0), mats["secondary"], col, bevel_w=0.006 * s)
        parent_to_bone(crest, arm_obj, "head")
        visor_brow = _make_box(f"{key}_HelmBrow", head_center + Vector((0, -0.092 * s, 0.086 * s)), (0.172 * s, 0.055 * s, 0.024 * s), (12, 0, 0), mats["secondary"], col, bevel_w=0.004 * s)
        parent_to_bone(visor_brow, arm_obj, "head")
        glow_strip = _make_box(f"{key}_HelmGlow", head_center + Vector((0, -0.114 * s, 0.090 * s)), (0.125 * s, 0.010 * s, 0.010 * s), (12, 0, 0), mats["accent"], col, bevel_w=0.002 * s)
        parent_to_bone(glow_strip, arm_obj, "head")

    elif hair_style == "spiky_electric":  # JavaScript
        cap = _make_sphere(f"{key}_HairCap", head_center + Vector((0, 0.026 * s, 0.056 * s)), (0.122 * s, 0.122 * s, 0.096 * s), mats["hair"], col)
        parent_to_bone(cap, arm_obj, "head")
        spikes = [
            ((0.00, -0.03, 0.12), (0.02, -0.10, 0.26), 0.034, 0.007),
            ((-0.07, -0.01, 0.10), (-0.16, -0.04, 0.23), 0.030, 0.007),
            ((0.07, -0.01, 0.10), (0.16, -0.04, 0.24), 0.030, 0.007),
            ((-0.04, 0.06, 0.11), (-0.12, 0.14, 0.23), 0.032, 0.007),
            ((0.05, 0.06, 0.11), (0.12, 0.15, 0.22), 0.032, 0.007),
            ((0.00, 0.09, 0.10), (0.00, 0.20, 0.18), 0.034, 0.008),
        ]
        for idx, (a, b, r0, r1) in enumerate(spikes):
            mat_sp = mats["accent"] if idx == 0 else mats["hair"]
            sp = _make_sculpted_tube(f"{key}_Spike_{idx}", head_center + Vector(a) * s, head_center + Vector(b) * s, r0 * s, r1 * s, mat_sp, col)
            parent_to_bone(sp, arm_obj, "head")

    elif hair_style == "knight_crown":  # Java
        helm = _make_sphere(f"{key}_KnightHelm", head_center + Vector((0, 0.026 * s, 0.056 * s)), (0.126 * s, 0.126 * s, 0.104 * s), mats["primary"], col)
        parent_to_bone(helm, arm_obj, "head")
        crown_rim = _make_torus(f"{key}_CrownRim", head_center + Vector((0, 0.008 * s, 0.098 * s)), 0.118 * s, 0.014 * s, (10, 0, 0), mats["secondary"], col)
        parent_to_bone(crown_rim, arm_obj, "head")
        plume = _make_sculpted_tube(f"{key}_Plume", head_center + Vector((0, 0.01 * s, 0.15 * s)), head_center + Vector((0, 0.19 * s, 0.22 * s)), 0.028 * s, 0.010 * s, mats["accent"], col)
        parent_to_bone(plume, arm_obj, "head")

    elif hair_style == "tactical_scouter":  # C#
        cap = _make_sphere(f"{key}_HairCap", head_center + Vector((0, 0.026 * s, 0.056 * s)), (0.124 * s, 0.124 * s, 0.098 * s), mats["hair"], col)
        parent_to_bone(cap, arm_obj, "head")
        bangs = _make_sculpted_tube(f"{key}_HairSweep", head_center + Vector((0.07 * s, -0.065 * s, 0.12 * s)), head_center + Vector((-0.095 * s, -0.060 * s, 0.075 * s)), 0.032 * s, 0.016 * s, mats["hair"], col)
        parent_to_bone(bangs, arm_obj, "head")
        scouter = _make_box(f"{key}_HoloScouter", head_center + Vector((-0.044 * s, -0.122 * s, 0.022 * s)), (0.068 * s, 0.008 * s, 0.042 * s), (0, 0, 14), mats["hologram"], col, bevel_w=0.002 * s)
        parent_to_bone(scouter, arm_obj, "head")

    elif hair_style == "sentinel_guard":  # Rust
        helm = _make_sphere(f"{key}_RustHelm", head_center + Vector((0, 0.026 * s, 0.058 * s)), (0.130 * s, 0.130 * s, 0.106 * s), mats["secondary"], col)
        parent_to_bone(helm, arm_obj, "head")
        guard = _make_box(f"{key}_BrowGuard", head_center + Vector((0, -0.094 * s, 0.084 * s)), (0.180 * s, 0.048 * s, 0.030 * s), (8, 0, 0), mats["primary"], col, bevel_w=0.006 * s)
        parent_to_bone(guard, arm_obj, "head")
        gear_crest = _make_torus(f"{key}_HeadGear", head_center + Vector((0, -0.118 * s, 0.088 * s)), 0.022 * s, 0.006 * s, (90, 0, 0), mats["accent"], col, major_segs=16)
        parent_to_bone(gear_crest, arm_obj, "head")

    elif hair_style == "elder_beard":  # C
        cap = _make_sphere(f"{key}_ElderHair", head_center + Vector((0, 0.028 * s, 0.056 * s)), (0.122 * s, 0.120 * s, 0.092 * s), mats["hair"], col)
        parent_to_bone(cap, arm_obj, "head")
        beard = _make_sculpted_tube(f"{key}_Beard", head_center + Vector((0, -0.072 * s, -0.085 * s)), head_center + Vector((0, -0.062 * s, -0.190 * s)), 0.050 * s, 0.014 * s, mats["hair"], col, scale_xy=(1.2, 0.65))
        parent_to_bone(beard, arm_obj, "head")
        stache = _make_box(f"{key}_Mustache", head_center + Vector((0, -0.110 * s, -0.036 * s)), (0.092 * s, 0.022 * s, 0.017 * s), (0, 0, 0), mats["hair"], col, bevel_w=0.006 * s)
        parent_to_bone(stache, arm_obj, "head")

    elif hair_style == "speed_visor":  # Go
        helm = _make_sphere(f"{key}_SpeedHelm", head_center + Vector((0, 0.028 * s, 0.056 * s)), (0.124 * s, 0.136 * s, 0.100 * s), mats["primary"], col)
        parent_to_bone(helm, arm_obj, "head")
        for side, sign in [("L", 1.0), ("R", -1.0)]:
            fin = _make_box(f"{key}_SpeedFin_{side}", head_center + Vector((0.095 * sign * s, 0.085 * s, 0.100 * s)), (0.016 * s, 0.145 * s, 0.042 * s), (22, 0, -14 * sign), mats["secondary"], col, bevel_w=0.004 * s)
            parent_to_bone(fin, arm_obj, "head")
        visor = _make_box(f"{key}_SpeedVisor", head_center + Vector((0, -0.105 * s, 0.082 * s)), (0.160 * s, 0.042 * s, 0.020 * s), (18, 0, 0), mats["hologram"], col, bevel_w=0.004 * s)
        parent_to_bone(visor, arm_obj, "head")

    elif hair_style == "safety_cap":  # TypeScript
        cap = _make_sphere(f"{key}_TSCap", head_center + Vector((0, 0.024 * s, 0.062 * s)), (0.126 * s, 0.126 * s, 0.094 * s), mats["primary"], col)
        parent_to_bone(cap, arm_obj, "head")
        brim = _make_box(f"{key}_TSBrim", head_center + Vector((0, -0.112 * s, 0.086 * s)), (0.150 * s, 0.092 * s, 0.012 * s), (6, 0, 0), mats["secondary"], col, bevel_w=0.004 * s)
        parent_to_bone(brim, arm_obj, "head")

    elif hair_style == "rookie_helmet":  # HTML
        helm = _make_sphere(f"{key}_HTMLHelm", head_center + Vector((0, 0.022 * s, 0.062 * s)), (0.136 * s, 0.134 * s, 0.104 * s), mats["primary"], col)
        parent_to_bone(helm, arm_obj, "head")
        stripe = _make_box(f"{key}_HTMLStripe", head_center + Vector((0, 0.01 * s, 0.156 * s)), (0.044 * s, 0.180 * s, 0.022 * s), (0, 0, 0), mats["secondary"], col, bevel_w=0.004 * s)
        parent_to_bone(stripe, arm_obj, "head")

    elif hair_style == "stone_monolith":  # Assembly
        slab = _make_box(f"{key}_StoneCrown", head_center + Vector((0, 0.032 * s, 0.095 * s)), (0.24 * s, 0.20 * s, 0.18 * s), (0, 0, 0), mats["primary"], col, bevel_w=0.018 * s)
        parent_to_bone(slab, arm_obj, "head")
        rune = _make_3d_text(f"{key}_HeadRune", "0xFF", head_center + Vector((0, -0.075 * s, 0.135 * s)), 0.055 * s, 0.008 * s, (90, 0, 0), mats["accent"], col)
        parent_to_bone(rune, arm_obj, "head")


def build_character(key, collection=None, apply_idle=True):
    """Build a complete rigged, sculpted, expressive 3D character for the given language key."""
    pal = CHARACTER_PALETTES[key]
    h = pal["height"]
    s = h / 1.82

    configs = {
        "python":     {"shoulder_w": 0.21, "hip_w": 0.105, "bulk": 0.96, "hair_style": "sleek_swept",      "hair_rgb": (0.08, 0.14, 0.26), "emblem": "PY",  "stance": "confident", "brow_tilt": -6,  "eye_scale": 1.05},
        "cpp":        {"shoulder_w": 0.27, "hip_w": 0.124, "bulk": 1.28, "hair_style": "battle_crest",     "hair_rgb": (0.08, 0.10, 0.16), "emblem": "C++", "stance": "power",     "brow_tilt": 16,  "eye_scale": 0.95, "brow_thick": 1.35},
        "javascript": {"shoulder_w": 0.20, "hip_w": 0.100, "bulk": 0.92, "hair_style": "spiky_electric",   "hair_rgb": (0.95, 0.52, 0.08), "emblem": "JS",  "stance": "chaotic",   "brow_tilt": -10, "eye_scale": 1.18},
        "java":       {"shoulder_w": 0.24, "hip_w": 0.116, "bulk": 1.14, "hair_style": "knight_crown",     "hair_rgb": (0.18, 0.12, 0.10), "emblem": "JAVA","stance": "knight",    "brow_tilt": 6,   "eye_scale": 1.00},
        "csharp":     {"shoulder_w": 0.22, "hip_w": 0.108, "bulk": 1.04, "hair_style": "tactical_scouter", "hair_rgb": (0.20, 0.14, 0.30), "emblem": "C#",  "stance": "confident", "brow_tilt": 5,   "eye_scale": 1.02},
        "rust":       {"shoulder_w": 0.26, "hip_w": 0.122, "bulk": 1.24, "hair_style": "sentinel_guard",   "hair_rgb": (0.22, 0.15, 0.12), "emblem": "RS",  "stance": "power",     "brow_tilt": 12,  "eye_scale": 0.96, "brow_thick": 1.25},
        "c_lang":     {"shoulder_w": 0.20, "hip_w": 0.102, "bulk": 0.88, "hair_style": "elder_beard",      "hair_rgb": (0.86, 0.88, 0.90), "emblem": "C",   "stance": "elder",     "brow_tilt": 8,   "eye_scale": 0.96, "brow_thick": 1.4},
        "go_lang":    {"shoulder_w": 0.21, "hip_w": 0.100, "bulk": 0.90, "hair_style": "speed_visor",      "hair_rgb": (0.10, 0.20, 0.28), "emblem": "GO",  "stance": "speed",     "brow_tilt": 4,   "eye_scale": 1.06},
        "typescript": {"shoulder_w": 0.20, "hip_w": 0.102, "bulk": 0.92, "hair_style": "safety_cap",       "hair_rgb": (0.10, 0.14, 0.22), "emblem": "TS",  "stance": "confident", "brow_tilt": -8,  "eye_scale": 1.08},
        "html":       {"shoulder_w": 0.21, "hip_w": 0.105, "bulk": 0.95, "hair_style": "rookie_helmet",    "hair_rgb": (0.22, 0.14, 0.10), "emblem": "<>",  "stance": "chaotic",   "brow_tilt": -12, "eye_scale": 1.20},
        "assembly":   {"shoulder_w": 0.33, "hip_w": 0.148, "bulk": 1.50, "hair_style": "stone_monolith",   "hair_rgb": (0.30, 0.30, 0.32), "emblem": "ASM", "stance": "power",     "brow_tilt": 18,  "eye_scale": 1.05, "brow_thick": 1.6},
    }
    cfg = configs[key]
    bulk = cfg["bulk"]

    if collection is None:
        collection = bpy.data.collections.new(f"Char_{pal['name']}")
        bpy.context.scene.collection.children.link(collection)

    mats = {
        "primary": make_armor_material(f"{key}_ArmorPrimary", pal["primary"], metallic=0.82 if key != "assembly" else 0.22, roughness=0.24 if key != "assembly" else 0.72),
        "secondary": make_armor_material(f"{key}_ArmorSecondary", pal["secondary"], metallic=0.86, roughness=0.20),
        "undersuit": make_undersuit_material(f"{key}_Undersuit", pal["undersuit"]),
        "accent": make_emissive_material(f"{key}_Emissive", pal["accent"], strength=7.5),
        "hologram": make_hologram_material(f"{key}_Hologram", pal["accent"], strength=3.6, alpha=0.34),
        "skin": make_skin_material(f"{key}_Skin", pal["skin"]),
        "sclera": make_eye_material(f"{key}_Sclera", (1, 1, 1), is_sclera=True),
        "iris": make_eye_material(f"{key}_Iris", pal["eye_color"]),
        "pupil": make_eye_material(f"{key}_Pupil", (0, 0, 0), is_pupil=True),
        "hair": make_matte_material(f"{key}_Hair", cfg["hair_rgb"], roughness=0.45),
        "dark_accent": make_matte_material(f"{key}_DarkAccent", (0.04, 0.04, 0.05), roughness=0.35),
        "mouth_inner": make_matte_material(f"{key}_MouthInner", (0.28, 0.07, 0.09), roughness=0.65),
    }

    arm_obj = create_humanoid_armature(
        pal["name"], height=h, shoulder_w=cfg["shoulder_w"], hip_w=cfg["hip_w"], collection=collection
    )
    bones = arm_obj.data.bones

    # 1. Head & Expressive Face
    _build_stylized_head_and_face(key, arm_obj, mats, collection, s, cfg)

    # 2. Neck & Collar
    neck_mesh = _make_sculpted_tube(f"{key}_Neck", bones["neck"].head_local - Vector((0, 0, 0.02 * s)), bones["neck"].tail_local + Vector((0, 0, 0.03 * s)), 0.054 * s * bulk ** 0.35, 0.046 * s * bulk ** 0.35, mats["undersuit"], collection)
    parent_to_bone(neck_mesh, arm_obj, "neck")
    collar = _make_torus(f"{key}_Collar", bones["chest"].tail_local + Vector((0, 0, -0.015 * s)), 0.105 * s * bulk ** 0.45, 0.022 * s, (12, 0, 0), mats["secondary"], collection)
    parent_to_bone(collar, arm_obj, "chest")

    # 3. Torso (Athletic V-Tapered Pelvis, Segmented Ab Armor, Full Heroic Cuirass + Glowing Emblem)
    pelvis_core = _make_sculpted_tube(f"{key}_PelvisCore", bones["pelvis"].head_local - Vector((0, 0, 0.04 * s)), bones["pelvis"].tail_local + Vector((0, 0, 0.02 * s)), 0.118 * s * bulk ** 0.58, 0.104 * s * bulk ** 0.58, mats["undersuit"], collection, scale_xy=(1.24, 0.80))
    parent_to_bone(pelvis_core, arm_obj, "pelvis")

    # Armored hip-plate tassets on pelvis
    pelvis_guard = _make_sculpted_cuirass(f"{key}_PelvisArmor", bones["pelvis"].head_local + Vector((0, 0, 0.05 * s)), 0.28 * s * bulk ** 0.62, 0.19 * s * bulk ** 0.58, 0.15 * s, mats["primary"], collection)
    parent_to_bone(pelvis_guard, arm_obj, "pelvis")

    belt = _make_torus(f"{key}_WaistBelt", bones["pelvis"].tail_local, 0.115 * s * bulk ** 0.58, 0.022 * s, (0, 0, 0), mats["secondary"], collection)
    belt.scale = (1.18, 0.82, 1.0)
    parent_to_bone(belt, arm_obj, "pelvis")

    buckle = _make_box(f"{key}_BeltBuckle", bones["pelvis"].tail_local + Vector((0, -0.104 * s * bulk ** 0.58, 0)), (0.064 * s, 0.024 * s, 0.040 * s), (0, 0, 0), mats["accent"], collection, bevel_w=0.005 * s)
    parent_to_bone(buckle, arm_obj, "pelvis")

    # Trim athletic undersuit waist (zero barrel shape!)
    spine_core = _make_sculpted_tube(f"{key}_Abs", bones["spine"].head_local - Vector((0, 0, 0.01 * s)), bones["spine"].tail_local + Vector((0, 0, 0.03 * s)), 0.096 * s * bulk ** 0.55, 0.128 * s * bulk ** 0.62, mats["undersuit"], collection, scale_xy=(1.22, 0.78), bulge=0.04)
    parent_to_bone(spine_core, arm_obj, "spine")

    # 3 Segmented Armored Ab Chevron Plates down front of abdomen
    for ab_i, ab_t in enumerate([0.22, 0.48, 0.74]):
        ab_p = bones["spine"].head_local.lerp(bones["spine"].tail_local, ab_t)
        ab_w = (0.14 + 0.05 * ab_t) * s * bulk ** 0.58
        ab_plate = _make_box(
            f"{key}_AbPlate_{ab_i}",
            ab_p + Vector((0, -0.092 * s * bulk ** 0.58 - 0.012 * ab_t * s, 0)),
            (ab_w, 0.032 * s, 0.052 * s),
            (-8, 0, 0),
            mats["primary"] if ab_i != 1 else mats["secondary"],
            collection,
            bevel_w=0.008 * s,
        )
        parent_to_bone(ab_plate, arm_obj, "spine")

    # Full Sculpted V-tapered superhero cuirass covering mid-to-upper chest cleanly
    chest_mid = (bones["spine"].head_local.lerp(bones["spine"].tail_local, 0.85) + bones["chest"].tail_local) * 0.5
    cuirass_w = 0.40 * s * bulk ** 0.72
    cuirass_d = 0.26 * s * bulk ** 0.68
    cuirass_h = 0.34 * s
    chest_plate = _make_sculpted_cuirass(f"{key}_ChestCuirass", chest_mid, cuirass_w, cuirass_d, cuirass_h, mats["primary"], collection)
    parent_to_bone(chest_plate, arm_obj, "chest")

    # Shoulder/collar V-trim
    for side, sign in [("L", 1.0), ("R", -1.0)]:
        trim = _make_sculpted_tube(
            f"{key}_ChestTrim_{side}",
            chest_mid + Vector((0.03 * sign * s, -cuirass_d * 0.48, 0.02 * s)),
            chest_mid + Vector((0.15 * sign * s * bulk ** 0.65, -cuirass_d * 0.32, 0.13 * s)),
            0.018 * s, 0.024 * s, mats["secondary"], collection
        )
        parent_to_bone(trim, arm_obj, "chest")

    # Back reactor pack
    backpack = _make_box(
        f"{key}_BackCore",
        chest_mid + Vector((0, cuirass_d * 0.45, 0.03 * s)),
        (0.19 * s * bulk ** 0.62, 0.08 * s, 0.21 * s),
        (-6, 0, 0),
        mats["secondary"],
        collection,
        bevel_w=0.016 * s,
    )
    parent_to_bone(backpack, arm_obj, "chest")
    back_glow = _make_box(
        f"{key}_BackGlow",
        chest_mid + Vector((0, cuirass_d * 0.45 + 0.042 * s, 0.03 * s)),
        (0.075 * s, 0.014 * s, 0.125 * s),
        (-6, 0, 0),
        mats["accent"],
        collection,
        bevel_w=0.003 * s,
    )
    parent_to_bone(back_glow, arm_obj, "chest")

    # Crisp recessed glowing 3D Language Emblem right in front of cuirass (-Y)
    emblem_y = -cuirass_d * 0.54
    emblem_frame = _make_cyl(
        f"{key}_EmblemFrame",
        chest_mid + Vector((0, emblem_y + 0.006 * s, 0.045 * s)),
        0.072 * s, 0.022 * s, (90, 0, 0), mats["dark_accent"], collection, verts=8, bevel_w=0.004 * s
    )
    parent_to_bone(emblem_frame, arm_obj, "chest")

    emblem_rim = _make_torus(
        f"{key}_EmblemRim",
        chest_mid + Vector((0, emblem_y - 0.004 * s, 0.045 * s)),
        0.072 * s, 0.008 * s, (90, 0, 0), mats["secondary"], collection, major_segs=8
    )
    parent_to_bone(emblem_rim, arm_obj, "chest")

    emblem_text = _make_3d_text(
        f"{key}_ChestEmblem",
        cfg["emblem"],
        chest_mid + Vector((0, emblem_y - 0.012 * s, 0.045 * s)),
        0.056 * s if len(cfg["emblem"]) <= 3 else 0.038 * s,
        0.008 * s,
        (90, 0, 0),
        mats["accent"],
        collection,
    )
    parent_to_bone(emblem_text, arm_obj, "chest")

    # 4. Arms, Sculpted Curved Pauldrons, Tapered Gauntlets & Articulated Hands
    for side, sign in [("L", 1.0), ("R", -1.0)]:
        ub = bones[f"upper_arm_{side}"]
        fb = bones[f"forearm_{side}"]
        hb = bones[f"hand_{side}"]

        pauldron = _make_sculpted_pauldron(
            f"{key}_Pauldron_{side}",
            ub.head_local + Vector((0.022 * sign * s * bulk ** 0.7, 0, 0.025 * s)),
            0.095 * s * bulk ** 0.78,
            sign,
            mats["primary"],
            collection,
        )
        parent_to_bone(pauldron, arm_obj, f"upper_arm_{side}")

        pauldron_trim = _make_torus(
            f"{key}_PauldronGlow_{side}",
            ub.head_local + Vector((0.028 * sign * s * bulk ** 0.7, 0, 0.025 * s)),
            0.088 * s * bulk ** 0.78, 0.009 * s, (0, 72 * sign, 0), mats["accent"], collection, major_segs=20
        )
        parent_to_bone(pauldron_trim, arm_obj, f"upper_arm_{side}")

        uarm = _make_sculpted_tube(f"{key}_UpperArm_{side}", ub.head_local, ub.tail_local, 0.056 * s * bulk ** 0.65, 0.048 * s * bulk ** 0.65, mats["undersuit"], collection)
        parent_to_bone(uarm, arm_obj, f"upper_arm_{side}")

        bicep_cuff = _make_sculpted_tube(
            f"{key}_BicepArmor_{side}",
            ub.head_local.lerp(ub.tail_local, 0.25),
            ub.head_local.lerp(ub.tail_local, 0.78),
            0.062 * s * bulk ** 0.65,
            0.056 * s * bulk ** 0.65,
            mats["primary"],
            collection,
        )
        parent_to_bone(bicep_cuff, arm_obj, f"upper_arm_{side}")

        elbow = _make_sphere(f"{key}_Elbow_{side}", fb.head_local, (0.048 * s * bulk ** 0.65, 0.048 * s * bulk ** 0.65, 0.048 * s * bulk ** 0.65), mats["secondary"], collection)
        parent_to_bone(elbow, arm_obj, f"forearm_{side}")

        gauntlet_scale = 1.30 if key in ("cpp", "rust") else 1.0
        gauntlet = _make_sculpted_tube(
            f"{key}_Gauntlet_{side}",
            fb.head_local,
            fb.tail_local,
            0.052 * s * bulk ** 0.65 * gauntlet_scale,
            0.058 * s * bulk ** 0.65 * gauntlet_scale,
            mats["primary"],
            collection,
            flare_end=0.14,
        )
        parent_to_bone(gauntlet, arm_obj, f"forearm_{side}")

        cuff = _make_torus(
            f"{key}_WristGlow_{side}",
            fb.tail_local + Vector((0, 0, 0.025 * s)),
            0.056 * s * bulk ** 0.65 * gauntlet_scale,
            0.008 * s,
            (0, 0, 0),
            mats["accent"],
            collection,
            major_segs=18,
        )
        parent_to_bone(cuff, arm_obj, f"forearm_{side}")

        hand_mid = (hb.head_local + hb.tail_local) * 0.5
        palm = _make_box(
            f"{key}_Hand_{side}",
            hand_mid,
            (0.062 * s * bulk ** 0.55 * gauntlet_scale, 0.046 * s * bulk ** 0.55 * gauntlet_scale, 0.102 * s),
            (0, 0, 0),
            mats["secondary"],
            collection,
            bevel_w=0.012 * s,
        )
        parent_to_bone(palm, arm_obj, f"hand_{side}")

        thumb = _make_sculpted_tube(
            f"{key}_Thumb_{side}",
            hand_mid + Vector((-0.028 * sign * s, -0.016 * s, 0.02 * s)),
            hand_mid + Vector((-0.046 * sign * s, -0.040 * s, -0.02 * s)),
            0.013 * s, 0.010 * s, mats["secondary"], collection
        )
        parent_to_bone(thumb, arm_obj, f"hand_{side}")

    # 5. Sculpted Organic Legs, Contoured Greaves & Sleek Hero Boots
    for side, sign in [("L", 1.0), ("R", -1.0)]:
        tb = bones[f"thigh_{side}"]
        sb = bones[f"shin_{side}"]
        fb = bones[f"foot_{side}"]

        thigh = _make_sculpted_tube(f"{key}_Thigh_{side}", tb.head_local, tb.tail_local, 0.084 * s * bulk ** 0.62, 0.064 * s * bulk ** 0.62, mats["undersuit"], collection)
        parent_to_bone(thigh, arm_obj, f"thigh_{side}")

        # Contoured armored thigh cuff (organic tube shell, NOT a block!)
        t_start = tb.head_local.lerp(tb.tail_local, 0.15)
        t_end = tb.head_local.lerp(tb.tail_local, 0.82)
        thigh_shell = _make_sculpted_tube(
            f"{key}_ThighArmor_{side}",
            t_start + Vector((0.008 * sign * s, -0.006 * s, 0)),
            t_end + Vector((0.006 * sign * s, -0.006 * s, 0)),
            0.092 * s * bulk ** 0.62,
            0.074 * s * bulk ** 0.62,
            mats["primary"],
            collection,
            scale_xy=(1.04, 1.08),
        )
        parent_to_bone(thigh_shell, arm_obj, f"thigh_{side}")

        knee = _make_sphere(
            f"{key}_KneeGuard_{side}",
            sb.head_local + Vector((0, -0.052 * s * bulk ** 0.55, 0)),
            (0.048 * s * bulk ** 0.55, 0.036 * s, 0.056 * s),
            mats["secondary"],
            collection,
        )
        parent_to_bone(knee, arm_obj, f"shin_{side}")

        shin = _make_sculpted_tube(
            f"{key}_Shin_{side}",
            sb.head_local,
            sb.tail_local,
            0.070 * s * bulk ** 0.65,
            0.056 * s * bulk ** 0.65,
            mats["primary"],
            collection,
            scale_xy=(1.0, 1.12),
            bulge=0.18,
        )
        parent_to_bone(shin, arm_obj, f"shin_{side}")

        boot, sole = _make_sculpted_boot(f"{key}_Boot_{side}", fb.head_local, s, bulk, mats["secondary"], mats["accent"], collection)
        parent_to_bone(boot, arm_obj, f"foot_{side}")
        parent_to_bone(sole, arm_obj, f"foot_{side}")

    # 6. Signature Gear & Abilities
    _attach_signature_gear(key, arm_obj, mats, collection, s)

    if apply_idle:
        apply_hero_idle_pose(arm_obj, frame=1, stance=cfg["stance"])

    return arm_obj, collection


def _attach_signature_gear(key, arm_obj, mats, col, s):
    """Attach unmistakable character-specific weapons, shields, drones, portals, and utility gear."""
    bones = arm_obj.data.bones

    if key == "python":
        belt_z = bones["pelvis"].tail_local.z
        for idx, ang_deg in enumerate([-55, -25, 25, 55, 140, -140]):
            ang = math.radians(ang_deg)
            pos = Vector((math.sin(ang) * 0.168 * s, -math.cos(ang) * 0.140 * s, belt_z - 0.01 * s))
            pod = _make_cyl(f"python_LibPod_{idx}", pos, 0.017 * s, 0.052 * s, (0, 0, 0), mats["secondary"] if idx % 2 == 0 else mats["accent"], col, verts=12)
            parent_to_bone(pod, arm_obj, "pelvis")
        for side in ("L", "R"):
            fb = bones[f"forearm_{side}"]
            mid = (fb.head_local + fb.tail_local) * 0.5
            ring = _make_torus(f"python_CodeRing_{side}", mid, 0.112 * s, 0.008 * s, (25, 30, 0), mats["hologram"], col)
            parent_to_bone(ring, arm_obj, f"forearm_{side}")
        drone_pos = bones["chest"].tail_local + Vector((-0.36 * s, -0.06 * s, 0.24 * s))
        drone_body = _make_sphere("python_AIDroneBody", drone_pos, (0.068 * s, 0.068 * s, 0.052 * s), mats["primary"], col)
        drone_eye = _make_sphere("python_AIDroneEye", drone_pos + Vector((0, -0.060 * s, 0)), (0.028 * s, 0.015 * s, 0.028 * s), mats["accent"], col)
        drone_ring = _make_torus("python_AIDroneRing", drone_pos, 0.105 * s, 0.009 * s, (12, 0, 0), mats["secondary"], col)
        for o in (drone_body, drone_eye, drone_ring):
            parent_to_bone(o, arm_obj, "chest")

    elif key == "cpp":
        for side, sign in [("L", 1.0), ("R", -1.0)]:
            fb = bones[f"forearm_{side}"]
            mid = (fb.head_local + fb.tail_local) * 0.5
            piston = _make_cyl(f"cpp_Piston_{side}", mid + Vector((0.08 * sign * s, 0.03 * s, 0)), 0.022 * s, 0.22 * s, (0, 0, 0), mats["secondary"], col, verts=12)
            parent_to_bone(piston, arm_obj, f"forearm_{side}")
            knuckle = _make_box(f"cpp_Knuckle_{side}", bones[f"hand_{side}"].tail_local + Vector((0, -0.035 * s, 0.04 * s)), (0.095 * s, 0.032 * s, 0.032 * s), (0, 0, 0), mats["accent"], col, bevel_w=0.005 * s)
            parent_to_bone(knuckle, arm_obj, f"hand_{side}")

    elif key == "javascript":
        chest_p = bones["chest"].head_local
        for idx, (offset, rot) in enumerate([
            ((0.28, -0.05, 0.18), (35, 20, 45)),
            ((-0.28, -0.06, 0.15), (-30, -25, -40)),
            ((0.22, 0.08, -0.10), (15, 55, 10)),
        ]):
            arc = _make_torus(f"js_SparkArc_{idx}", chest_p + Vector(offset) * s, 0.095 * s, 0.007 * s, rot, mats["accent"], col, major_segs=18)
            parent_to_bone(arc, arm_obj, "chest")
        portal = _make_torus("js_BackPortal", chest_p + Vector((0, 0.22 * s, 0.08 * s)), 0.24 * s, 0.014 * s, (90, 0, 0), mats["hologram"], col)
        parent_to_bone(portal, arm_obj, "chest")

    elif key == "java":
        chest_mid = (bones["spine"].tail_local + bones["chest"].tail_local) * 0.5
        mug = _make_cyl("java_CoffeeCore", chest_mid + Vector((0, -0.155 * s, -0.01 * s)), 0.042 * s, 0.065 * s, (0, 0, 0), mats["accent"], col, verts=16)
        parent_to_bone(mug, arm_obj, "chest")
        rh = bones["hand_R"].tail_local
        hilt = _make_cyl("java_SwordHilt", rh + Vector((0, -0.08 * s, 0.02 * s)), 0.016 * s, 0.24 * s, (78, 0, 0), mats["secondary"], col, verts=12)
        guard = _make_box("java_SwordGuard", rh + Vector((0, -0.19 * s, 0.044 * s)), (0.22 * s, 0.032 * s, 0.038 * s), (78, 0, 0), mats["secondary"], col, bevel_w=0.005 * s)
        blade = _make_box("java_SwordBlade", rh + Vector((0, -0.62 * s, 0.134 * s)), (0.068 * s, 0.88 * s, 0.018 * s), (12, 0, 0), mats["accent"], col, bevel_w=0.004 * s)
        for o in (hilt, guard, blade):
            parent_to_bone(o, arm_obj, "hand_R")

    elif key == "csharp":
        lf = (bones["forearm_L"].head_local + bones["forearm_L"].tail_local) * 0.5
        holo1 = _make_torus("csharp_HoloRing1", lf + Vector((0.06 * s, -0.06 * s, 0)), 0.14 * s, 0.008 * s, (70, 25, 0), mats["hologram"], col)
        holo2 = _make_torus("csharp_HoloRing2", lf + Vector((0.08 * s, -0.08 * s, 0.03 * s)), 0.19 * s, 0.006 * s, (70, 25, 0), mats["accent"], col)
        parent_to_bone(holo1, arm_obj, "forearm_L")
        parent_to_bone(holo2, arm_obj, "forearm_L")
        rh = bones["hand_R"].tail_local
        blade = _make_box("csharp_EnergyBlade", rh + Vector((0, -0.45 * s, 0.08 * s)), (0.038 * s, 0.72 * s, 0.012 * s), (10, 0, 0), mats["accent"], col, bevel_w=0.003 * s)
        parent_to_bone(blade, arm_obj, "hand_R")

    elif key == "rust":
        lf = (bones["forearm_L"].head_local + bones["forearm_L"].tail_local) * 0.5 + Vector((0.12 * s, -0.06 * s, -0.04 * s))
        shield_body = _make_cyl("rust_ShieldBody", lf, 0.34 * s, 0.036 * s, (0, 82, 0), mats["secondary"], col, verts=6, bevel_w=0.010 * s)
        shield_rim = _make_torus("rust_ShieldRim", lf + Vector((0.018 * s, 0, 0)), 0.33 * s, 0.016 * s, (0, 82, 0), mats["accent"], col, major_segs=6)
        shield_gear = _make_torus("rust_ShieldGear", lf + Vector((0.025 * s, 0, 0)), 0.14 * s, 0.022 * s, (0, 82, 0), mats["primary"], col, major_segs=12)
        shield_holo = _make_cyl("rust_ShieldAura", lf + Vector((0.032 * s, 0, 0)), 0.38 * s, 0.008 * s, (0, 82, 0), mats["hologram"], col, verts=6)
        for o in (shield_body, shield_rim, shield_gear, shield_holo):
            parent_to_bone(o, arm_obj, "forearm_L")

    elif key == "c_lang":
        rh = bones["hand_R"].tail_local + Vector((-0.02 * s, -0.04 * s, 0.15 * s))
        shaft = _make_cyl("c_StaffShaft", rh, 0.018 * s, 1.88 * s, (6, 0, 0), mats["secondary"], col, verts=14)
        top = rh + Vector((0, -0.095 * s, 0.94 * s))
        head_ring = _make_torus("c_StaffRing", top, 0.088 * s, 0.016 * s, (90, 0, 0), mats["primary"], col)
        core = _make_sphere("c_StaffCore", top, (0.040 * s, 0.040 * s, 0.040 * s), mats["accent"], col)
        for o in (shaft, head_ring, core):
            parent_to_bone(o, arm_obj, "hand_R")

    elif key == "go_lang":
        for side, sign in [("L", 1.0), ("R", -1.0)]:
            fb = bones[f"foot_{side}"]
            jet = _make_cyl(f"go_BootJet_{side}", Vector((fb.head_local.x, fb.head_local.y + 0.075 * s, 0.075 * s)), 0.038 * s, 0.11 * s, (72, 0, 0), mats["secondary"], col, verts=16)
            flame = _make_cyl(f"go_JetGlow_{side}", Vector((fb.head_local.x, fb.head_local.y + 0.135 * s, 0.060 * s)), 0.028 * s, 0.06 * s, (72, 0, 0), mats["accent"], col, verts=16)
            parent_to_bone(jet, arm_obj, f"foot_{side}")
            parent_to_bone(flame, arm_obj, f"foot_{side}")
            wing = _make_box(f"go_AeroWing_{side}", bones["chest"].head_local + Vector((0.18 * sign * s, 0.18 * s, 0.06 * s)), (0.018 * s, 0.28 * s, 0.075 * s), (22, 0, -24 * sign), mats["accent"], col, bevel_w=0.004 * s)
            parent_to_bone(wing, arm_obj, "chest")

    elif key == "typescript":
        lh = bones["hand_L"].tail_local + Vector((0.02 * s, -0.09 * s, -0.02 * s))
        helm = _make_sphere("ts_SpareHelmet", lh, (0.11 * s, 0.12 * s, 0.09 * s), mats["accent"], col)
        parent_to_bone(helm, arm_obj, "hand_L")

    elif key == "html":
        for side, sign, glyph in [("L", 1.0, ">"), ("R", -1.0, "<")]:
            ub = bones[f"upper_arm_{side}"]
            tag = _make_3d_text(f"html_Tag_{side}", glyph, ub.head_local + Vector((0.14 * sign * s, -0.02 * s, 0.08 * s)), 0.20 * s, 0.020 * s, (90, 0, 0), mats["accent"], col)
            parent_to_bone(tag, arm_obj, f"upper_arm_{side}")

    elif key == "assembly":
        ch = bones["chest"].head_local
        for idx, (pos, txt) in enumerate([((-0.52, -0.05, 0.30), "MOV"), ((0.52, -0.05, 0.30), "JMP"), ((0.0, 0.26, 0.52), "NOP")]):
            slab = _make_box(f"asm_Slab_{idx}", ch + Vector(pos) * s, (0.22 * s, 0.04 * s, 0.14 * s), (0, 0, 0), mats["primary"], col, bevel_w=0.01 * s)
            lbl = _make_3d_text(f"asm_Rune_{idx}", txt, ch + Vector(pos) * s + Vector((0, -0.025 * s, 0)), 0.07 * s, 0.008 * s, (90, 0, 0), mats["accent"], col)
            parent_to_bone(slab, arm_obj, "chest")
            parent_to_bone(lbl, arm_obj, "chest")
