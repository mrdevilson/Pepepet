"""Rig the approved sculpture, add a groom and export the same data for Unity and glTF."""
from pathlib import Path
from math import sin,cos,pi
import struct,json,io
import anatomy as rig
import gestures, book
import climb, idle as vignettes
from moves import catalog,props,toys,perform
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter,map_coordinates
from PIL import Image

root=Path(__file__).resolve().parent
build=root.parent/'Build'
build.mkdir(exist_ok=True)
rng=np.random.default_rng(617)
def read(path):
    with path.open('rb') as file:
        magic,version,total,span,kind=struct.unpack('<4sIIII',file.read(20))
        assert magic==b'glTF' and version==2
        g=json.loads(file.read(span))
        file.read(8)
        return g,file.read()
g,blob=read(root/'PepeCat-Lite.glb')
def array(idx):
    a=g['accessors'][idx];v=g['bufferViews'][a['bufferView']]
    dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
    n={'VEC3':3,'SCALAR':1}[a['type']]
    return np.frombuffer(blob,dtype=dt,offset=v.get('byteOffset',0)+a.get('byteOffset',0),
                         count=a['count']*n).reshape(-1,n).copy()

# A tile of tapered directional fibres and a softer underlying coat.
n=512
y,x=np.mgrid[:n,:n]
def noise(sigma):
    f=gaussian_filter(rng.normal(size=(n,n)),sigma,mode='wrap')
    return f/f.std()
flow=noise((34,26))*3+noise((11,12))*.68
fur=map_coordinates(.64*noise((7,.67))+.31*noise((3,.4))+.23*noise((13,1.6)),
                    [y,x+flow],order=1,mode='grid-wrap')
fibres=np.clip(215+fur*11+noise((24,8))*3,133,255).astype('uint8')
texture=io.BytesIO()
Image.fromarray(fibres).convert('RGB').save(texture,format='PNG')
tex=texture.getvalue()
(build/'MintCoat.png').write_bytes(tex)

# Absolute joint pivots in glTF axes (+Y up, +Z toward viewer).
joints=[];names={};rest=[];parents=[]
def joint(name,pos,parent='Root'):
    names[name]=len(joints);joints.append(name)
    rest.append(pos);parents.append(names[parent] if parent else -1)
joint('Root',(0,0,0),None)
joint('Chest',(0,.43,.15))
joint('Hip',(0,.38,-.54))
joint('Head',(0,1,.46))
for sign,k in [(-1,'L'),(1,'R')]:
    joint('Ear'+k,(sign*.49,1.39,.4),'Head')
    joint('Blink'+k,(sign*.32,1.134,1.17),'Head')
    joint('Shut'+k,(sign*.35,1.12,1.125),'Head')
rig.add_joints(joint)
gestures.add_face(joint)
for k in "LR":
    for hook,foot,d in [('Hook','Paw',.269),('Spur','Hock',.245)]:
        joint(hook+k, np.array(rest[names[foot+k]])+[0,-.043,d],foot+k)
joint('Tail0',(0,.3,-.92),'Hip')
for i,point in enumerate([(-.06,.5,-1.26),(.03,.81,-1.28),(.095,1.14,-1.18),(-.04,1.37,-1.1)]):
    joint('Tail'+str(i+1),point,'Tail'+str(i))
for prop in props:joint(prop,(0,0,0))
for name,offset in [('Point',gestures.KNUCKLE),('Curl',gestures.FOLD)]:
    joint(name,np.array(rest[names['PawR']])+offset,'PawR')
rest=np.array(rest)
local=rest.copy()
for i,parent in enumerate(parents):
    if parent>=0:local[i]-=rest[parent]

def ease(a,b,v):
    t=np.clip((v-a)/(b-a),0,1)
    return t*t*(3-2*t)
def skin(name,p):
    x,y,z=p.T
    w=np.zeros((len(p),len(joints)))
    def put(bone,value):w[:,names[bone]]=value
    side='L' if x.mean()<0 else 'R'
    if name in book.LEAVES:book.bind(name,x,put)
    elif name in props or name.startswith('Shut') or name.startswith('Pads'):put(name,1)
    elif 'Hooked tail' in name:
        t=np.clip((y-.32)*3.51,0,4)
        for i in range(5):put('Tail'+str(i),np.maximum(0,1-abs(i-t)))
    elif name.startswith(('Arm','Leg')):
        s=name[-1]
        upper,lower=('Shoulder','Elbow') if name[:3]=='Arm' else ('Thigh','Knee')
        d=y-rest[names[lower+s],1]
        high=ease(0,.30,d)
        low=ease(0,-.30,d)
        put(upper+s,high);put(lower+s,low);put('Bend'+name,1-high-low)
    elif name=='ChestBody':
        hip=ease(.37,-.41,z)
        put('Hip',hip);put('Chest',1-hip)
    elif name.startswith('Pinna'):put('Ear'+name[-1],1)
    elif 'Cheeks and brow' in name:
        chin=.48*ease(.617,.407,y)*ease(.67,1.03,z)*ease(.63,.2,abs(x))
        put('LowerLip',chin);put('Head',1-chin)
    elif name=='PawR':
        toe=ease(.032,.164,z-.996)
        index=ease(-.031,-.124,x-.43)
        put('Point',toe*index);put('Curl',toe*(1-index));put('PawR',1-toe)
    elif name in names:put(name,1)
    elif 'pupil' in name or 'Glint' in name:rig.eye_skin(x,y,side,put)
    elif any(term in name for term in ('pupil','Glint','lid','Lid','Sclera','Eye socket','Eye corner','Tear duct','Upper fold')):
        put('Blink'+side,1)
    else:put('Head',1)
    ids=np.argsort(-w,axis=1)[:,:4]
    vals=np.take_along_axis(w,ids,axis=1)
    assert np.max(np.abs(vals.sum(axis=1)-1))<1e-4,name
    return ids,vals

def normalize(x):
    return x/np.maximum(1e-7,np.linalg.norm(x,axis=1)[:,None])
def coat_uv(name,p):
    x,y,z=p.T
    if 'Cheeks' in name:
        return np.column_stack([x*1.02+.34*x*(y-.9)+.36*np.sign(x)*(1.26-z)*ease(0,.86,abs(x)),y+.22*x*x+.25*z])
    if 'Pinna' in name:return np.column_stack([x+.43*z,y])
    if 'tail' in name:return np.column_stack([x+.76*z,y+.33*x])
    return np.column_stack([x+.51*y+.07*np.sin(4*z),z+.32*y])
def tufts(name,p,normals,faces):
    # Sample short triangular fibres by surface area. Embedded bases avoid detached tips.
    v=p[faces]
    area=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)/2
    sel=rng.choice(len(area),int(area.sum()*630),p=area/area.sum())
    tri=faces[sel]
    bary=rng.dirichlet([1,1,1],len(sel))[:,:,None]
    base=(p[tri]*bary).sum(axis=1)
    n=normalize((normals[tri]*bary).sum(axis=1))
    x,y,z=base.T
    ok=y>.05
    direction=np.stack([x*.5,-.66*np.ones_like(y),-np.ones_like(z)],axis=1)
    if 'Cheeks' in name:
        ok &= (z<.71) | (abs(x)>.781) | (y>1.59)
        direction=np.stack([x,-.75*np.ones_like(y),.46-z],axis=1)
    if 'Pinna' in name:
        ok &= z<.37
        direction[:,1]=1
    if 'tail' in name:direction[:,1]=1.8
    base,n,direction=base[ok],n[ok],direction[ok]
    d=normalize(direction-(direction*n).sum(axis=1)[:,None]*n+rng.normal(0,.16,base.shape))
    b=normalize(np.cross(n,d))
    length=rng.uniform(.014,.039,(len(d),1))
    width=rng.uniform(.0016,.0045,(len(d),1))
    tip=base+d*length+n*length*.52
    a=base-n*.0023
    pos=np.stack([a-b*width,a+b*width,tip],axis=1).reshape(-1,3)
    return pos,normalize(np.repeat(n,3,axis=0)+rng.normal(0,.085,pos.shape)),np.arange(len(pos)).reshape(-1,3)

parts={}
def add(mat,name,p,n,faces,lips=None):
    if name in book.LEAVES:p,n,faces=book.leaf_mesh(p,n,faces)
    if lips is None:
        bone,weight=skin(name,p)
    else:
        bone=np.tile([names['UpperLip'],names['LowerLip'],names['Head'],0],(len(p),1))
        weight=np.column_stack((lips,1-lips.sum(axis=1),np.zeros(len(p))))
    uv=coat_uv(name,p) if mat in (9,10) else np.zeros((len(p),2))
    if mat==14:
        # Concha rings run from the lip inward. Shade gradually into the recess.
        uv[:,0]=np.repeat(np.linspace(.998,.002,8),len(p)//8)
        uv[:,1]=np.clip((p[:,1]-1.36)/.61,.002,.998)
    parts.setdefault(mat,[]).append((p,n,uv,bone,weight,faces))
for node in g['nodes']:
    if 'mesh' not in node:continue
    name=node['name']
    if any(k in name for k in ('Pinna','Inner velvet','hind leg','Toe fold','Torso','Double lip','Lip border','Smile corner','Mouth seam')):continue
    prim=g['meshes'][node['mesh']]['primitives'][0]
    p,n=(array(prim['attributes'][k]) for k in ('POSITION','NORMAL'))
    f=array(prim['indices']).astype('i4').reshape(-1,3)
    mat=prim['material']
    if mat==1 and any(s in name for s in ('Cheeks','Pinna','Torso','hind leg','tail')):
        mat=9
        add(10,name,*tufts(name,p,n,f))
    add(mat,name,p,n,f)

rig.rebuild(add,tufts,rest,names)

# Closed eyes follow the face instead of collapsing the white sclera to a visible line.
from scipy.interpolate import LinearNDInterpolator
def patch(name,material,vertices,normals):
    rings,sides=vertices.shape[:2]
    faces=[]
    for i in range(rings-1):
        for j in range(sides):
            a=i*sides+j;b=i*sides+(j+1)%sides
            faces.extend([[a,b,b+sides],[a,b+sides,a+sides]])
    add(material,name,vertices.reshape(-1,3),normals.reshape(-1,3),np.asarray(faces))
face=next(piece[0] for piece in parts[9] if piece[0][:,1].max()>1.6 and len(piece[0])>2000)
shell=face[face[:,2]>.55]
surface=LinearNDInterpolator(shell[:,:2],shell[:,2])
u=np.linspace(0,1,50)
circle=np.arange(12)*2*pi/12
for sign,k in [(-1,'L'),(1,'R')]:
    x=sign*(.039+.645*u)
    y=1.157-.076*np.sin(pi*u)
    z=surface(x,y)+.009
    assert np.isfinite(z).all()
    n=np.zeros((len(x),12,3))
    n[:,:,1]=np.cos(circle);n[:,:,2]=np.sin(circle)
    q=np.stack((x,y,z),1)[:,None,:]+(.014*np.sin(u*pi)**.44)[:,None,None]*n
    patch('Shut'+k,5,q,n)
    for dx,forward,r in [(0,.962,.099),(-.157,1.091,.049),(0,1.14,.052),(.155,1.085,.047)]:
        t=np.linspace(-pi*.499,pi*.499,13)[:,None]
        n=np.stack((np.cos(t)*np.cos(circle),np.sin(t)*np.ones_like(circle),np.cos(t)*np.sin(circle)),axis=-1)
        q=n*np.array([r,.027,.86*r])+[sign*(.428+dx),.014,forward]
        patch('Pads'+k,7,q,n)
toys(patch)
gestures.mouth(add,surface)
climb.claws(patch,rest,names)

def pose(action,t,raw=False):
    tr=local.copy();eul=np.zeros_like(tr);sc=np.ones_like(tr)
    a=2*pi*t
    def move(name,d=(0,0,0),e=(0,0,0),s=(1,1,1)):
        k=names[name];tr[k]+=d;eul[k]=e;sc[k]=s
    def pulse(l,m,r):return ease(l,m,t)*ease(r,m,t)
    walk=float(action=='Walk');nap=float(action=='Sleep');held=float(action=='Held')
    pet=ease(0,.16,t)*ease(1,.82,t) if action=='Pet' else 0
    wave=ease(.115,.30,t)*ease(.9,.72,t) if action=='Wave' else 0
    sit=1 if action=='Sit' else (ease(0,.215,t)*ease(1,.78,t) if action=='Wave' else 0)
    stretch=ease(0,.35,t)*ease(.98,.67,t) if action=='Stretch' else 0
    spring=action=='Jump'
    hop=max(0,1-((t-.49)/.267)**2) if spring else 0
    squat=pulse(0,.185,.29)+pulse(.68,.80,1) if spring else 0
    idle=float(action=='Idle')
    breathe=sin(a*(2 if idle else 1))
    look=idle*(pulse(.03,.24,.47)-.77*pulse(.52,.73,.96))
    rise=walk*(.242+.042*cos(2*a))+.205*held+.12*hop
    move('Root',(0,.81*hop,0),(0,0,2.3*held*sin(a)))
    move('Chest',(.023*walk*sin(a),rise+.21*sit-.055*squat-.054*stretch+.014*breathe, -.054*sit),
         (14*sit-12*stretch,0,0),(1+.025*squat,1-.12*nap+.018*breathe,1-.09*sit))
    move('Hip',(0,rise+.242*stretch-.04*squat+.012*breathe,-.041*stretch+.07*sit),
         (-12*stretch,0,0),(1,1-.08*nap+.012*breathe,1-.07*sit))
    move('Head',(.072*pet*sin(a*2),rise+.295*sit-.148*pet-.176*nap-.16*stretch-.095*squat+.022*breathe,
               -.143*sit+.117*stretch+.035*nap),
         (-4+1.65*breathe-15*pet+6*stretch-9*hop+8*nap,9-13*look+7*walk-5*nap,4*look+9*pet*sin(2*a)+5*nap-7*wave+1.6*walk*sin(a)))
    for i,(s,k) in enumerate([(-1,'L'),(1,'R')]):
        twitch=pulse(.555+i*.076,.604+i*.076,.68+i*.076)
        blink=max(nap,pet,stretch,wave if s<0 else 0,
                  pulse(.31,.346,.392) if idle or action=="Sit" else 0,
                  pulse(.787,.834,.88) if idle else 0)
        move('Ear'+k,e=(8*hop+9*pet+6*held,6*s*twitch,-s*(17*twitch+20*pet+15*nap+8*stretch)))
        move('Blink'+k,(0,.017*blink,-.175*ease(.76,.91,blink)),s=(1,1-.98*blink,1))
        move('Shut'+k,(0,0,-.14*ease(.78,.59,blink)))
        phase=a+i*pi
        lift=max(0,sin(phase))*walk
        wavePaw=wave if i==0 else 0
        move('Pads'+k,(0,.077*(1-wavePaw),0))
        pawZ=-.205*walk*cos(phase)-.092*walk-.317*sit+.169*stretch+.097*held*sin(phase)-.11*held+.136*hop
        move('Shoulder'+k,(-.08*wavePaw,.48*rise+.14*sit+.13*wavePaw,pawZ*.37),(-24*wavePaw,0,0))
        move('Paw'+k,(-wavePaw*(.373+.119*sin(3*a)),.115*lift+.122*hop+.063*held*(1+sin(phase))+wavePaw*(.56+.074*cos(a*3)),pawZ+wavePaw*.34),
             (-64*wavePaw-8*lift+27*held+9*hop,0,wavePaw*(24*sin(3*a)-21)))
        ph=phase+pi*.64
        move('Hock'+k,(0,.119*walk*max(0,sin(ph))+.079*hop+.029*held*(1+cos(ph)),
                                 -.20*walk*cos(ph)-.135*walk-.158*hop+.061*held*cos(ph)+.062*sit),
             (8*hop+14*held,0,0))
    for j in range(5):
        b=a-j*.387
        move('Tail'+str(j),e=(2*sin(b+.4)+3*stretch-2,2*cos(b),
             (3.8-2.7*nap)*sin(b)+1.8*walk*cos(b)+(-15,-7,1,6,9)[j]*(1-.65*walk)))
    perform(action,t,local,names,tr,eul,sc)
    for hook in ('HookL','HookR','SpurL','SpurR'):sc[names[hook]]=[1,.001,.001]
    if action in vignettes.names:vignettes.animate(action,t,names,tr,eul,sc)
    if action in ('Reach','Climb','Mount'):climb.animate(action,t,names,tr,eul,sc)
    if action in rig.GAITS:rig.gait(action,t,local,names,tr,eul,sc)
    rig.gaze(action,t,names,tr,sc)
    if raw:return tr,eul,sc
    return solve_pose(action,t,tr,eul,sc)

def solve_pose(action,t,tr,eul,sc):
    quats=Rotation.from_euler('xyz',eul,degrees=True).as_quat()
    rig.solve(action,t,local,names,tr,eul,sc,quats)
    if action=="Read":book.pose(t,names,tr,quats,sc)
    gestures.finish(action,t,names,tr,quats,sc)
    return tr,quats,sc

clips={name:count for name,count,title in catalog}
assert len(clips)==len(catalog)==41
tracks={name:np.array([np.hstack(pose(name,i/count)) for i in range(count+1)],dtype='<f4') for name,count in clips.items()}
for frames in tracks.values():
    for j in range(1,len(frames)):
        q=frames[j,:,3:7];q[(q*frames[j-1,:,3:7]).sum(1)<0]*=-1
(root/'actions.json').write_text(json.dumps([dict(name=name,frames=count,title=title,speed=rig.GAITS.get(name,(0,0))[1],fps=rig.FPS if name in rig.GAITS or name in ("Reach","Climb","Mount") else 25,entry=rig.RAMPS.get(name,(10,10))[0],exit=rig.RAMPS.get(name,(10,10))[1]) for name,count,title in catalog],ensure_ascii=False,indent=2))
# Pack primitives once per material, keeping the inverse hull in a single-sided pass.
materials=g['materials']
for title,shade in [('Short coat',[.102,.255,.006,1]),('Guard hairs',[.139,.313,.009,1])]:
    materials.append(dict(name=title,doubleSided=True,pbrMetallicRoughness=dict(
       metallicFactor=0,roughnessFactor=.96,baseColorFactor=shade,baseColorTexture={'index':0})))
for title,color in [('Turquoise',[.025,.55,.53,1]),('Sun',[1,.54,.023,1]),('Lilac',[.34,.12,.7,1]),('Ear rose',[1,1,1,1]),('Indigo case',[.054,.048,.128,1]),('Aluminium',[.38,.44,.66,1]),('Cloth cover',[.447,.039,.042,1]),('Paper',[.98,.84,.608,1]),('Smoke',[.014,.039,.076,1]),('Sky',[.193,.456,.622,1]),('Mouth',[.072,.004,.007,1]),('Tongue',[.97,.113,.186,1])]:
    materials.append(dict(name=title,doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.63,baseColorFactor=color)))
nodes=[]
for i,name in enumerate(joints):
    entry=dict(name=name,translation=local[i].tolist())
    children=[j for j,v in enumerate(parents) if v==i]
    first=tracks['Idle'][0,i]
    entry.update(translation=first[:3].tolist(),rotation=first[3:7].tolist(),scale=first[7:].tolist())
    if children:entry['children']=children
    nodes.append(entry)
doc=dict(asset={'version':'2.0','generator':'Pepepet',
                'copyright':'Original Pepepet models and animations (c) 2026 mrdevilson. CC BY-NC 4.0, https://creativecommons.org/licenses/by-nc/4.0/ . Third-party rights excluded.',
                'extras':{'source':'https://github.com/mrdevilson/Pepepet'}},extensionsUsed=g['extensionsUsed'],
         nodes=nodes,scene=0,scenes=[{'nodes':[0,len(joints)]}],materials=materials,
         meshes=[{'name':'Pepe Cat','primitives':[]}],accessors=[],bufferViews=[],animations=[])
nodes.append({'name':'PepeCat','mesh':0,'skin':0})
data=bytearray()
def view(buf):
    while len(data)%4:data.append(0)
    doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(buf)))
    data.extend(buf)
    return len(doc['bufferViews'])-1
def acc(v,kind=None,stats=False):
    v=np.ascontiguousarray(v)
    count=v.shape[0]
    v=v.reshape(count,-1)
    record=dict(bufferView=view(v.tobytes()),componentType={np.dtype('uint16'):5123,np.dtype('uint32'):5125,np.dtype('float32'):5126}[v.dtype],
                count=count,type=kind or {1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}[v.shape[1]])
    if stats:record.update(min=v.min(axis=0).tolist(),max=v.max(axis=0).tolist())
    doc['accessors'].append(record)
    return len(doc['accessors'])-1
doc['images']=[dict(name='Moss fibres',mimeType='image/png',bufferView=view(tex))]
v,u=np.mgrid[0:1:128j,0:1:128j]
occlusion=np.clip(.62*ease(.04,.98,u)+.38*ease(.92,.08,v),0,1)
ear_color=[116,39,38]+occlusion[:,:,None]*[137,118,85]
ear=io.BytesIO()
Image.fromarray(ear_color.astype('uint8')).save(ear,format='PNG')
(build/'Concha.png').write_bytes(ear.getvalue())
doc['images'].append(dict(name='Ear velvet',mimeType='image/png',bufferView=view(ear.getvalue())))
doc['textures']=[dict(source=0),dict(source=1)]
materials[14]['pbrMetallicRoughness']['baseColorTexture']={'index':1}
ibm=np.tile(np.eye(4,dtype='f'),(len(joints),1,1))
ibm[:,3,:3]=-rest
doc['skins']=[dict(name='Pond cat rig',skeleton=0,joints=list(range(len(joints))),inverseBindMatrices=acc(ibm))]
with (build/'MintRig.bin').open('wb') as fp:
    def integer(number):fp.write(struct.pack('<i',number))
    def text(name):
        b=name.encode();integer(len(b));fp.write(b)
    integer(len(joints))
    for i,name in enumerate(joints):
        text(name);integer(parents[i]);fp.write(local[i].astype('<f4').tobytes())
    integer(len(parts))
    for key,pieces in sorted(parts.items()):
        offset=0;tris=[]
        for p,_,_,_,_,f in pieces:
            tris.append(f+offset);offset+=len(p)
        p,n,uv,bones,w=[np.concatenate([row[i] for row in pieces]) for i in range(5)]
        faces=np.concatenate(tris).flatten().astype('<u4')
        attributes={'POSITION':acc(p.astype('f'),stats=True),'NORMAL':acc(normalize(n).astype('f')),
                    'JOINTS_0':acc(bones.astype('uint16')),'WEIGHTS_0':acc(w.astype('f'))}
        if key>=9:attributes['TEXCOORD_0']=acc(uv.astype('f'))
        doc['meshes'][0]['primitives'].append(dict(attributes=attributes,indices=acc(faces),material=key))
        integer(key);integer(len(p));integer(len(faces))
        fp.write(np.hstack((p,n,uv,bones,w)).astype('<f4').tobytes());fp.write(faces.tobytes())
    integer(len(tracks))
    for name,frames in tracks.items():
        text(name);integer(len(frames));integer(rig.FPS if name in rig.GAITS or name in ("Reach","Climb","Mount") else 25);fp.write(frames.tobytes())
        clock=acc(np.arange(len(frames),dtype='f')/(rig.FPS if name in rig.GAITS or name in ("Reach","Climb","Mount") else 25),stats=True)
        channels=[];samplers=[]
        for i in range(len(joints)):
            for path,start,end in [('translation',0,3),('rotation',3,7),('scale',7,10)]:
                v=frames[:,i,start:end]
                default=tracks['Idle'][0,i,start:end]
                # glTF viewers restore node defaults. Blender NLA restores bind channels.
                # Explicitly key constant offsets where these two defaults differ.
                bind=local[i] if path=='translation' else [0,0,0,1] if path=='rotation' else [1,1,1]
                if np.allclose(v,default) and np.allclose(v,bind):continue
                channels.append(dict(sampler=len(samplers),target=dict(node=i,path=path)))
                samplers.append(dict(input=clock,output=acc(v),interpolation='LINEAR'))
        doc['animations'].append(dict(name=name,channels=channels,samplers=samplers))
doc['buffers']=[dict(byteLength=len(data))]
header=json.dumps(doc,separators=(',',':')).encode()
header+=b' '*(-len(header)%4);data+=b'\0'*(-len(data)%4)
with (root/'PepeCat-Animated.glb').open('wb') as fp:
    fp.write(struct.pack('<4sIIII',b'glTF',2,28+len(header)+len(data),len(header),0x4e4f534a))
    fp.write(header);fp.write(struct.pack('<II',len(data),0x004e4942));fp.write(data)
print('Exported',len(joints),'joints',len(parts),'materials',len(tracks),'actions')

# The portable model retains its 41 actions. These extra samples bridge them
# on the desktop, where no real-time joint solver is running.
from transitions import export as export_transitions
export_transitions(build/'GaitBlends.bin',pose,solve_pose,names)
