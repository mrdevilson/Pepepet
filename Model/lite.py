"""Generate a reduced static copy. Rebuild outlines from the reduced polygons."""
import bpy
from pathlib import Path
import numpy as np
root=Path.cwd()/'Model'
bpy.ops.wm.open_mainfile(filepath=str(root/'PepeCat.blend'))
original=bpy.data.materials['Silhouette']
ink=bpy.data.materials['Outline'].copy()
ink.name='Ink single sided'
ink.use_backface_culling=True
for ob in list(bpy.context.scene.objects):
    if ob.type!='MESH':continue
    if ob.data.materials[0]==original:
        bpy.data.objects.remove(ob,do_unlink=True)
        continue
    bpy.context.view_layer.objects.active=ob
    m=ob.modifiers.new('Reduce',type='DECIMATE')
    m.ratio=.062 if len(ob.data.polygons)>7000 else .28
    bpy.ops.object.modifier_apply(modifier=m.name)
    if 'ink_width' in ob:
        d=ob.data
        verts=np.empty(len(d.vertices)*3,dtype=np.float32);ns=verts.copy()
        d.vertices.foreach_get('co',verts);d.vertices.foreach_get('normal',ns)
        geo=d.copy()
        geo.vertices.foreach_set('co',verts+ns*.004*ob['ink_width'])
        geo.flip_normals()
        geo.materials.clear();geo.materials.append(ink)
        edge=bpy.data.objects.new('Ink '+ob.name,geo)
        ob.users_collection[0].objects.link(edge);edge.parent=ob
bpy.ops.export_scene.gltf(filepath=str(root/'PepeCat-Lite.glb'),export_format='GLB',export_animations=False,export_yup=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'PepeCat-Lite.glb'))
print("Reimported",len(bpy.context.scene.objects),"nodes",sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH'),"triangles")
