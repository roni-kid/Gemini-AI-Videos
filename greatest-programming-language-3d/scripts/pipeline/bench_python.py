import sys, time
sys.path.insert(0, r'C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language')
import bpy
from scripts.characters.render_turnarounds import setup_studio
from scripts.characters.hero_builder import build_character
from scripts.common.render_utils import create_aimed_camera

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = setup_studio((0.10, 0.85, 1.0))
scene.render.resolution_x = 960
scene.render.resolution_y = 1080
scene.cycles.samples = 32
build_character("python", apply_idle=True)
cam = create_aimed_camera("Cam", (1.20, -3.10, 1.02), (0, 0, 0.95), lens=52.0, fstop=4.2)
scene.camera = cam
scene.render.filepath = r'C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language\renders\previews\bench_python.png'
t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"BENCH_PYTHON_OPTIX: {time.time() - t0:.2f}s")
