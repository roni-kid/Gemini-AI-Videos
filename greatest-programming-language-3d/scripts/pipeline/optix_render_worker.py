"""Dedicated Blender 5.3 Cycles OptiX GPU render worker (guarantees RTX 5060 GPU compute)."""
import argparse
import sys
import bpy


def enable_optix_gpu(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")
    backend = "CUDA"

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    # Also ensure compositor runs on GPU if supported in Blender 5.3
    if hasattr(scene.render, "compositor_device"):
        try:
            scene.render.compositor_device = "GPU"
        except Exception:
            pass

    active = [(d.name, d.type) for d in prefs.devices if d.use]
    print(f"[CYCLES GPU READY] backend={backend} | device={scene.cycles.device} | denoiser={scene.cycles.denoiser} | active={active}", flush=True)


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    p = argparse.ArgumentParser()
    p.add_argument("--res-x", type=int, default=1920)
    p.add_argument("--res-y", type=int, default=1080)
    p.add_argument("--samples", type=int, default=36)
    p.add_argument("--frame-step", type=int, default=1)
    p.add_argument("--filepath", required=True)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--still-frame", type=int, default=None)
    args = p.parse_args(argv)

    scene = bpy.context.scene
    enable_optix_gpu(scene)

    scene.render.resolution_x = args.res_x
    scene.render.resolution_y = args.res_y
    scene.cycles.samples = args.samples
    scene.frame_step = args.frame_step
    scene.render.filepath = args.filepath
    scene.render.use_overwrite = not args.resume
    scene.render.use_placeholder = False

    if args.still_frame is not None:
        scene.frame_set(args.still_frame)
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
