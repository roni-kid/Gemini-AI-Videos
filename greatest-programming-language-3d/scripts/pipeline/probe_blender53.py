import bpy, sys
print("BLENDER_VERSION:", bpy.app.version_string)
print("PYTHON_VERSION:", sys.version)
prefs = bpy.context.preferences.addons['cycles'].preferences
for backend in ['OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'NONE']:
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        devs = [(d.name, d.type, d.use) for d in prefs.devices]
        print(f"BACKEND {backend}: {devs}")
    except Exception as e:
        print(f"BACKEND {backend}: ERR {e}")
# Check principled BSDF sockets
mat = bpy.data.materials.new("ProbeMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
print("BSDF_INPUTS:", [i.name for i in bsdf.inputs])
# Check render engines
print("ENGINES:", [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
# Check denoising options
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
print("DENOISERS:", [e.identifier for e in scene.cycles.bl_rna.properties['denoiser'].enum_items])
# Check compositor node tree API in 5.3
print("HAS_USE_NODES:", hasattr(scene, 'use_nodes'), "HAS_COMP_TREE:", hasattr(scene, 'compositing_node_group'))
# Check action/keyframe API
arm_data = bpy.data.armatures.new("TestArm")
arm_obj = bpy.data.objects.new("TestArmObj", arm_data)
bpy.context.collection.objects.link(arm_obj)
arm_obj.keyframe_insert(data_path="location", frame=1)
act = arm_obj.animation_data.action
print("ACTION_TYPE:", type(act), "HAS_FCURVES:", hasattr(act, 'fcurves'), "HAS_LAYERS:", hasattr(act, 'layers'), "HAS_SLOTS:", hasattr(act, 'slots'))
