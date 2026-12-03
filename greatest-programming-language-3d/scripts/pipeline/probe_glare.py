import bpy
tree = bpy.data.node_groups.new("TestComp", "CompositorNodeTree")
g = tree.nodes.new("CompositorNodeGlare")
print("GLARE_INPUTS:", [(i.name, getattr(i, 'default_value', None)) for i in g.inputs])
print("GLARE_PROPS:", [p.identifier for p in g.bl_rna.properties if not p.is_readonly])
