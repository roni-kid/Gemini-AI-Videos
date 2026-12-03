"""Blender 5.3 Cycles OptiX render, color management, compositor, and camera helpers."""
import bpy
import math
from mathutils import Vector


def configure_cycles_optix(
    scene=None,
    samples=40,
    res_x=1920,
    res_y=1080,
    fps=24,
    adaptive_threshold=0.025,
    use_motion_blur=True,
    preview_mode=False,
):
    """Configure Blender 5.3 Cycles on NVIDIA RTX OptiX with AI denoising & AgX."""
    if scene is None:
        scene = bpy.context.scene

    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.render.film_transparent = False

    # Enable ONLY OPTIX GPU devices (RTX 5060)
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    optix_found = False
    for dev in prefs.devices:
        if dev.type == 'OPTIX':
            dev.use = True
            optix_found = True
        else:
            dev.use = False
    if not optix_found:
        prefs.compute_device_type = 'CUDA'
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == 'CUDA')

    scene.cycles.device = 'GPU'
    scene.cycles.samples = 16 if preview_mode else samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06 if preview_mode else adaptive_threshold
    scene.cycles.adaptive_min_samples = 8 if preview_mode else 16

    # Denoising (OptiX AI denoiser with OpenImageDenoise fallback)
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPTIX'
    except Exception:
        try:
            scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass
    if hasattr(scene.cycles, 'denoising_input_passes'):
        try:
            scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        except Exception:
            pass

    # Balanced light bounces for fast, clean stylized 3D + volumetrics
    scene.cycles.max_bounces = 6 if preview_mode else 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 5.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    # Motion blur
    scene.render.use_motion_blur = use_motion_blur and (not preview_mode)
    scene.render.motion_blur_shutter = 0.45

    # Persistent data speeds up multi-frame animation renders dramatically
    if hasattr(scene.render, 'use_persistent_data'):
        scene.render.use_persistent_data = True

    # Cinematic AgX color management
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        try:
            scene.view_settings.look = 'AgX - Medium High Contrast'
        except Exception:
            scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.15
    scene.view_settings.gamma = 1.0

    return scene


def setup_cinematic_compositor(scene=None, glare_threshold=1.1, glare_strength=0.35, glare_size=0.65):
    """Set up Blender 5.3 compositor node group with subtle Bloom glare."""
    if scene is None:
        scene = bpy.context.scene

    try:
        tree = bpy.data.node_groups.new("CinematicCompositor", "CompositorNodeTree")
        if hasattr(tree, 'interface'):
            tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')

        rl = tree.nodes.new('CompositorNodeRLayers')
        rl.location = (-400, 0)

        glare = tree.nodes.new('CompositorNodeGlare')
        glare.location = (-80, 0)
        glare.inputs['Type'].default_value = 'Bloom'
        glare.inputs['Quality'].default_value = 'Medium'
        glare.inputs['Threshold'].default_value = glare_threshold
        glare.inputs['Strength'].default_value = glare_strength
        glare.inputs['Size'].default_value = glare_size

        out = tree.nodes.new('NodeGroupOutput')
        out.location = (260, 0)

        tree.links.new(rl.outputs['Image'], glare.inputs['Image'])
        tree.links.new(glare.outputs['Image'], out.inputs['Image'])

        # Only attach after every node & link succeeded
        scene.compositing_node_group = tree
        return tree
    except Exception as e:
        print(f"[Compositor] Skipped custom compositor setup: {e}")
        return None


def create_aimed_camera(name, location, target, lens=50.0, fstop=2.8, use_dof=True, collection=None):
    """Create a camera aimed precisely at a 3D target point with cinematic DoF."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 5000.0
    cam_data.sensor_width = 36.0

    cam_obj = bpy.data.objects.new(name, cam_data)
    (collection or bpy.context.scene.collection).objects.link(cam_obj)
    cam_obj.location = Vector(location)

    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    if use_dof:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = direction.length
        cam_data.dof.aperture_fstop = fstop

    return cam_obj


def add_area_light(name, location, target, energy, color=(1, 1, 1), size=2.0, shape='RECTANGLE', size_y=None, collection=None):
    """Add a directional studio/cinematic area light aimed at target."""
    light_data = bpy.data.lights.new(name=name, type='AREA')
    light_data.energy = energy
    light_data.color = color
    light_data.shape = shape
    light_data.size = size
    if shape == 'RECTANGLE' and size_y is not None:
        light_data.size_y = size_y

    light_obj = bpy.data.objects.new(name=name, object_data=light_data)
    (collection or bpy.context.scene.collection).objects.link(light_obj)
    light_obj.location = Vector(location)
    direction = Vector(target) - Vector(location)
    light_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return light_obj
