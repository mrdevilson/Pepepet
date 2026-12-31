"""Validate the serialized rig, foot contacts, ocular movement and joint lengths."""
from pathlib import Path
from math import sin, radians
import struct,json
import numpy as np
from scipy.spatial.transform import Rotation

folder=Path(__file__).resolve().parent
catalog=json.loads((folder/'actions.json').read_text())
with (folder/'PepeCat-Animated.glb').open('rb') as file:
    file.seek(12)
    n,_=struct.unpack('<II',file.read(8))
    model=json.loads(file.read(n))
    file.read(8)
    blob=file.read()

def array(index):
    a=model['accessors'][index]
    b=model['bufferViews'][a['bufferView']]
    return np.frombuffer(blob,'<f4',offset=b.get('byteOffset',0),count=b['byteLength']//4).reshape(a['count'],-1)
def unpack(clip,frames):
    nodes=model['nodes']
    tracks={}
    defaults={'translation':[0,0,0],'rotation':[0,0,0,1],'scale':[1,1,1]}
    for node in nodes:
        for prop,d in defaults.items():
            tracks[node['name'],prop]=np.tile(node.get(prop,d),(frames,1))
    for channel in clip['channels']:
        target=channel['target']
        samples=array(clip['samplers'][channel['sampler']]['output'])
        assert np.isfinite(samples).all() and len(samples)==frames
        tracks[nodes[target['node']]['name'],target['path']]=samples
    return tracks

assert len(model['animations'])==len(catalog)==41
for clip,meta in zip(model['animations'],catalog):
    name=clip['name']
    assert name==meta['name']
    tracks=unpack(clip,meta['frames']+1)
    def pos(j):return tracks[j,'translation']
    for k in 'LR':
        for upper,lower,end,a,b,z in [('Shoulder','Elbow','Paw',.335,.524,-.138),
                                      ('Thigh','Knee','Hock',.371,.425,-.111)]:
            foot=pos(end+k)
            wrist=foot+Rotation.from_quat(tracks[end+k,'rotation']).apply([0,.035,z])
            for delta,length in [(pos(upper+k)-pos(lower+k),a),(pos(lower+k)-wrist,b)]:
                assert np.max(abs(np.linalg.norm(delta,axis=1)-length))<1e-5,name
            assert np.allclose(tracks[end+k,'scale'],1)
            if meta['speed']:
                # With camera yaw 44° + the movement turn of 23°, the stance
                # toes must stay put when the desktop window translates.
                x=foot[:,2]*sin(radians(67))/3.752+np.arange(len(foot))*meta['speed']
                on_ground=np.abs(foot[:,1]-.16)<1e-5
                support=on_ground[:-1]&on_ground[1:]
                assert support.sum()>=3
                drift=np.abs(np.diff(x)[support]).max()*448
                assert drift<.025,(name,drift)
    if meta['speed']:
        assert meta['fps']==60
        for side in 'LR':
            # In the gathered run pose keep a separate lane for the back feet.
            separation=(pos('Paw'+side)-pos('Hock'+side))/np.array([.54,.32,.54])
            assert np.linalg.norm(separation,axis=1).min()>1,name
        feet=np.stack([pos(j)[:,1] for j in ('PawR','PawL','HockL','HockR')])
        if name=='Run':assert (feet.min(axis=0)>.2).sum()>=4
        else:assert np.allclose(feet.min(axis=0),.16,atol=.0001)
    if name in ('Idle','Sit'):
        left=pos('GazeL4_0')[:,0];right=pos('GazeR4_0')[:,0]
        assert np.ptp(left)>.18 and np.allclose(left-left[0],right-right[0],atol=.0001)
    if name.startswith('Idle') or name in ('Sit','Sleep','Held','Climb','Walk','Run','Sneak'):
        for joint,v in tracks.items():
            assert np.allclose(v[0],v[-1],atol=1e-5),(name,joint)
print('41 clips checked: fixed limbs, rigid paws, foot contacts, loops and gaze.')
