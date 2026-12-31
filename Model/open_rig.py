"""Package the portable glTF rig in a Blender scene with the original lights."""
from pathlib import Path
import bpy,json
root=Path.cwd()
bpy.ops.wm.open_mainfile(filepath=str(root/'Model/PepeCat.blend'))
for obj in list(bpy.context.scene.objects):
    if obj.type not in ('LIGHT','CAMERA'):bpy.data.objects.remove(obj,do_unlink=True)
bpy.context.scene.render.fps=60
bpy.ops.import_scene.gltf(filepath=str(root/'Model/PepeCat-Animated.glb'))
scene=bpy.context.scene
for camera in bpy.data.cameras:
    camera.ortho_scale=4.55
    camera.shift_y=.113
# The inverted ink shell must not cast internal shadows in path-traced renders.
outline=bpy.data.materials['Silhouette'].node_tree
mix=next(node for node in outline.nodes if node.type=='MIX_SHADER')
rays=outline.nodes.new('ShaderNodeLightPath')
maximum=outline.nodes.new('ShaderNodeMath')
maximum.operation='MAXIMUM'
outline.links.new(mix.inputs[0].links[0].from_socket,maximum.inputs[0])
outline.links.new(rays.outputs['Is Shadow Ray'],maximum.inputs[1])
outline.links.new(maximum.outputs[0],mix.inputs[0])
for key in ['Short coat','Guard hairs','Ear rose']:
    tree=bpy.data.materials[key].node_tree
    shader=next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
    tree.links.new(shader.inputs['Base Color'].links[0].from_socket,shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value=.34
scene.render.fps=60
for ob in scene.objects:
    if ob.type=='MESH':
        for slot in ob.material_slots:
            if slot.material and slot.material.name.startswith('Ink single sided'):
                slot.material=bpy.data.materials['Silhouette']
    if ob.type=='ARMATURE':
        rig=ob
        print('rig',ob.name,len(ob.data.bones),[(t.name,len(t.strips)) for t in ob.animation_data.nla_tracks])
        assert len(ob.data.bones)==110
print('Actions',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
# One named strip per action, laid end-to-end for convenient scrubbing.
anim=rig.animation_data
anim.action=None
start=1
tracks={t.name:t for t in anim.nla_tracks}
for entry in json.loads((root/'Model/actions.json').read_text()):
    name=entry['name']
    track=tracks[name];track.mute=False
    strip=track.strips[0]
    strip.extrapolation='NOTHING'
    strip.frame_start=start
    strip.frame_end=start+round(bpy.data.actions[name].frame_range[1])
    strip.action_frame_start=0
    strip.scale=1
    scene.timeline_markers.new(name,frame=start)
    start=round(strip.frame_end)+1
scene.frame_start=1;scene.frame_end=start-1
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Model/PepeCat-Animated.blend'))
scene.cycles.samples=5
scene.render.resolution_percentage=55
for name in ('Idle','Walk','Stretch','Wave','Held','Run','Butterfly','Typing','Call','Climb','IdleTail','IdleListen','Read','Shades','Beg'):
    scene.frame_set(scene.timeline_markers[name].frame+int(bpy.data.actions[name].frame_range[1]*(.38 if name=="Read" else .52)))
    scene.render.filepath=str(root/('Build/rig'+name+'.png'))
    bpy.ops.render.render(write_still=True)
