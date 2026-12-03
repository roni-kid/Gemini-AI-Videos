"""Procedural PBR material library for stylized animated cyber-humanoids & Mount Algorithm."""
import bpy


def _srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def rgba(rgb, alpha=1.0):
    return (_srgb_to_linear(rgb[0]), _srgb_to_linear(rgb[1]), _srgb_to_linear(rgb[2]), alpha)


def get_or_create_mat(name):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        mat.node_tree.nodes.clear()
        return mat
    mat = bpy.data.materials.new(name=name)
    # In Blender 5.3 materials use nodes by default
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def make_armor_material(name, base_rgb, metallic=0.82, roughness=0.26, coat=0.45, bump_strength=0.04):
    """High-craft stylized anodized/painted metallic armor with zero-ray-overhead micro-detail."""
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (250, 0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Coat Roughness'].default_value = 0.12

    tex_coord = nodes.new('ShaderNodeTexCoord')
    tex_coord.location = (-700, 0)

    noise = nodes.new('ShaderNodeTexNoise')
    noise.location = (-450, -100)
    noise.inputs['Scale'].default_value = 35.0
    noise.inputs['Detail'].default_value = 5.0
    noise.inputs['Roughness'].default_value = 0.60
    links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])

    # Fast procedural tonal variation (zero extra raytracing overhead)
    dark_rgb = (base_rgb[0] * 0.72, base_rgb[1] * 0.72, base_rgb[2] * 0.76)
    mix_col = nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.location = (0, 200)
    mix_col.inputs['A'].default_value = rgba(dark_rgb)
    mix_col.inputs['B'].default_value = rgba(base_rgb)
    links.new(noise.outputs['Fac'], mix_col.inputs['Factor'])
    links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])

    # Roughness variation from noise
    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (-100, -60)
    map_r.inputs['From Min'].default_value = 0.25
    map_r.inputs['From Max'].default_value = 0.75
    map_r.inputs['To Min'].default_value = max(0.06, roughness - 0.08)
    map_r.inputs['To Max'].default_value = min(0.85, roughness + 0.10)
    links.new(noise.outputs['Fac'], map_r.inputs['Value'])
    links.new(map_r.outputs['Result'], bsdf.inputs['Roughness'])

    # Fine surface micro-bump
    bump = nodes.new('ShaderNodeBump')
    bump.location = (0, -240)
    bump.inputs['Strength'].default_value = bump_strength
    bump.inputs['Distance'].default_value = 0.005
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_undersuit_material(name, base_rgb=(0.08, 0.10, 0.14)):
    """Hex/carbon tech-fabric undersuit with subtle sheen."""
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (550, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (220, 0)
    bsdf.inputs['Base Color'].default_value = rgba(base_rgb)
    bsdf.inputs['Metallic'].default_value = 0.18
    bsdf.inputs['Roughness'].default_value = 0.56
    bsdf.inputs['Sheen Weight'].default_value = 0.35

    tex_coord = nodes.new('ShaderNodeTexCoord')
    tex_coord.location = (-550, -150)

    vor = nodes.new('ShaderNodeTexVoronoi')
    vor.location = (-300, -150)
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 95.0
    links.new(tex_coord.outputs['Object'], vor.inputs['Vector'])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (-40, -150)
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.003
    links.new(vor.outputs['Distance'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_skin_material(name, skin_rgb=(0.86, 0.72, 0.62)):
    """Pixar/Overwatch-style stylized animated skin with warm sheen (fast OptiX-friendly shading)."""
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (450, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (120, 0)
    bsdf.inputs['Base Color'].default_value = rgba(skin_rgb)
    bsdf.inputs['Roughness'].default_value = 0.44
    bsdf.inputs['Specular IOR Level'].default_value = 0.38
    bsdf.inputs['Sheen Weight'].default_value = 0.22
    bsdf.inputs['Sheen Roughness'].default_value = 0.55
    bsdf.inputs['Sheen Tint'].default_value = rgba((1.0, 0.78, 0.68))

    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_emissive_material(name, glow_rgb, strength=6.0, base_rgb=None):
    """Crisp glowing energy core / trim / hologram accent."""
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (450, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (120, 0)
    bsdf.inputs['Base Color'].default_value = rgba(base_rgb or glow_rgb)
    bsdf.inputs['Roughness'].default_value = 0.18
    bsdf.inputs['Emission Color'].default_value = rgba(glow_rgb)
    bsdf.inputs['Emission Strength'].default_value = strength

    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_hologram_material(name, glow_rgb, strength=3.5, alpha=0.38):
    """Translucent Fresnel-edged sci-fi hologram / shield / code glyph shader."""
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (550, 0)

    lw = nodes.new('ShaderNodeLayerWeight')
    lw.location = (-250, 120)
    lw.inputs['Blend'].default_value = 0.35

    em = nodes.new('ShaderNodeEmission')
    em.location = (0, 140)
    em.inputs['Color'].default_value = rgba(glow_rgb)
    em.inputs['Strength'].default_value = strength

    transp = nodes.new('ShaderNodeBsdfTransparent')
    transp.location = (0, -80)

    math_add = nodes.new('ShaderNodeMath')
    math_add.operation = 'ADD'
    math_add.use_clamp = True
    math_add.location = (0, 280)
    math_add.inputs[1].default_value = alpha
    links.new(lw.outputs['Facing'], math_add.inputs[0])

    mix = nodes.new('ShaderNodeMixShader')
    mix.location = (280, 40)
    links.new(math_add.outputs['Value'], mix.inputs['Fac'])
    links.new(transp.outputs['BSDF'], mix.inputs[1])
    links.new(em.outputs['Emission'], mix.inputs[2])
    links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return mat


def make_eye_material(name, iris_rgb, is_sclera=False, is_pupil=False):
    """Expressive glossy animated eye shader (sclera, glowing stylized iris, or deep pupil)."""
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (450, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (120, 0)

    if is_sclera:
        bsdf.inputs['Base Color'].default_value = rgba((0.96, 0.97, 0.99))
        bsdf.inputs['Roughness'].default_value = 0.08
        bsdf.inputs['Coat Weight'].default_value = 1.0
        bsdf.inputs['Coat Roughness'].default_value = 0.03
    elif is_pupil:
        bsdf.inputs['Base Color'].default_value = rgba((0.02, 0.02, 0.03))
        bsdf.inputs['Roughness'].default_value = 0.05
        bsdf.inputs['Coat Weight'].default_value = 1.0
    else:
        bsdf.inputs['Base Color'].default_value = rgba(iris_rgb)
        bsdf.inputs['Roughness'].default_value = 0.12
        bsdf.inputs['Coat Weight'].default_value = 0.9
        bsdf.inputs['Emission Color'].default_value = rgba(iris_rgb)
        bsdf.inputs['Emission Strength'].default_value = 0.9

    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_matte_material(name, base_rgb, roughness=0.55):
    """Clean stylized matte material for hair, brows, boots, straps, mouth interior."""
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (400, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (120, 0)
    bsdf.inputs['Base Color'].default_value = rgba(base_rgb)
    bsdf.inputs['Roughness'].default_value = roughness
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat
