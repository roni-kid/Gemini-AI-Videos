import sys, time
sys.path.insert(0, r'C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language')
import bpy
from scripts.common.render_utils import configure_cycles_optix, setup_cinematic_compositor, create_aimed_camera, add_area_light
from scripts.common.materials import make_armor_material, make_emissive_material

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = configure_cycles_optix(samples=24, res_x=640, res_y=360, preview_mode=False)
setup_cinematic_compositor(scene)

bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.8, location=(0, 0, 0.8))
sph = bpy.context.active_object
bpy.ops.object.shade_smooth()
sph.data.materials.append(make_armor_material("TestArmor", (0.14, 0.42, 0.78)))

bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0.8), major_radius=1.1, minor_radius=0.05)
tor = bpy.context.active_object
tor.data.materials.append(make_emissive_material("TestGlow", (0.98, 0.80, 0.16), strength=8.0))

add_area_light("Key", (3, -3, 4), (0, 0, 0.8), energy=250, size=2.0)
cam = create_aimed_camera("Cam", (0, -4, 1.5), (0, 0, 0.8), lens=50)
scene.camera = cam
scene.render.filepath = r'C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language\renders\previews\optix_smoke.png'

t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"SMOKE_RENDER_DONE in {time.time() - t0:.2f}s | denoiser={scene.cycles.denoiser} | device={scene.cycles.device}")
