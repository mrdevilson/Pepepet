"""Build the three-view sculpture. Run with Blender 5 in background mode from project root."""
import bpy, math, os, sys
import numpy as np
from math import sin, cos, pi, sqrt, exp, tanh
from mathutils import Vector
from pathlib import Path

out=Path.cwd()/'Model'
proof='--proof' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=6 if proof else 24
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.cycles.transparent_max_bounces=16
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new("Studio")
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.85
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_percentage=100
unit=.004

def mat(name,h,rough=.85):
    c=tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=c
    m.roughness=rough
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=c
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Specular IOR Level'].default_value=.06
    bs.inputs['Emission Color'].default_value=c
    bs.inputs['Emission Strength'].default_value=.35
    return m
leaf=mat("Leaf green","496f10")
pink=mat("Inner ears","d16e5c")
lip=mat("Burnt orange","c44c1f")
white=mat("Ivory","fffdf7")
pupil=mat("Obsidian","0b090e")
ink=mat("Outline","140f0b")
crease=mat("Deep olive","24320a")
light=mat("Eye glints","ffffff")
light.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,1,1,1)
light.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.75
model=bpy.data.collections.new("Pepe Cat")
scene.collection.children.link(model)
def group(name):
    obj=bpy.data.objects.new(name,None)
    obj.empty_display_size=.12
    model.objects.link(obj)
    return obj
skull=group("Head")
body=group("Body")
mouth=group("Smile")
mouth.parent=skull

def mesh(name,verts,faces,material,parent,shell=0):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata((np.array(verts)*unit).tolist(),[],faces)
    geo.update()
    geo.materials.append(material)
    for face in geo.polygons:face.use_smooth=True
    obj=bpy.data.objects.new(name,geo)
    obj.parent=parent
    model.objects.link(obj)
    if shell:obj['ink_width']=shell
    return obj

def rings(name,shape,material,parent,steps=60,sides=40,shell=1.8,flip=False):
    vs=[];fs=[]
    for i in range(steps+1):
        for j in range(sides):
            vs.append(shape(i/steps,j*2*pi/sides))
            if i:
                a=(i-1)*sides+j;b=(i-1)*sides+(j+1)%sides
                f=(a,b,b+sides,a+sides)
                fs.append(f[::-1] if flip else f)
    fs.extend([tuple(range(sides-1,-1,-1)),tuple(range(sides*steps,sides*(steps+1)))])
    return mesh(name,vs,fs,material,parent,shell)

def oval(name,p,r,m,parent,outline=1.6,powr=1):
    def point(t,a):
        v=pi*(t-.5)*.9999
        h=math.copysign(abs(sin(v))**powr,v)
        s=cos(v)**powr
        return (p[0]+r[0]*s*cos(a),p[1]+r[1]*s*sin(a),p[2]+r[2]*h)
    return rings(name,point,m,parent,36,56,outline)

def line(name,fn,width,material=ink,parent=skull,steps=48):
    def pt(t,a):
        p=Vector(fn(t))
        d=(Vector(fn(min(1,t+.0001)))-Vector(fn(max(0,t-.0001)))).normalized()
        side=d.cross(Vector((0,1,0))).normalized()
        up=d.cross(side)
        w=width(t) if callable(width) else width*min(1,max(.01,sin(pi*t)*18))
        return p+w*(cos(a)*side+sin(a)*up)
    return rings(name,pt,material,parent,steps,10,0)

# Smooth unions sampled on a regular lattice, with an averaged crossing per cell.
def implicit(name,lo,hi,h,field,material,parent,shell):
    dims=np.ceil((np.array(hi)-lo)/h).astype(int)+1
    x,y,z=np.ogrid[tuple(slice(0,n) for n in dims)]
    f=field(*[np.float32(a*h+b) for a,b in zip((x,y,z),lo)])
    neg=f<0
    for k in range(3):
        assert not neg.take([0,-1],axis=k).any(),name
    fs=[];ids=np.full(dims,-1,dtype=np.int32)
    cells=[];coords=[]
    for axis in range(3):
        idx=np.argwhere(np.diff(neg,axis=axis))
        e=np.eye(3,dtype=int)
        before=f[tuple(idx.T)]
        after=f[tuple((idx+e[axis]).T)]
        p=idx+(before/(before-after))[:,None]*e[axis]
        a=e[(axis+1)%3];b=e[(axis+2)%3]
        q=np.stack([idx,idx-a,idx-a-b,idx-b],axis=1)
        q[before>0]=q[before>0,::-1]
        cells.append(q);coords.append(p)
    adj=np.concatenate(cells)
    points=np.concatenate(coords)
    ids[tuple(adj.reshape(-1,3).T)]=1
    indices=np.where(ids==1)
    ids[indices]=np.arange(len(indices[0]))
    faces=ids[tuple(adj.transpose(2,0,1))]
    ix=faces.flatten()
    sums=np.column_stack([np.bincount(ix,weights=np.repeat(points[:,k],4)) for k in range(3)])
    vertices=(sums/np.bincount(ix)[:,None])*h+lo
    return mesh(name,vertices,faces.tolist(),material,parent,shell)

def ell(x,y,z,a,b,c):
    return (np.sqrt((x/a)**2+(y/b)**2+(z/c)**2)-1)*min(a,b,c)
def blend(a,b,k):
    return np.minimum(a,b)-np.maximum(0,k-np.abs(a-b))**2/(4*k)

# Face depth is sampled from the actual surface for the raised features.
def headfield(x,y,z):
    x=np.abs(x)
    cheek=ell(x,y+115,z-237,234,183,143)
    crown=ell(x,y+95,z-281,204,167,126)
    brow=ell(x-69,y+154,z-303,135,143,127)
    jaw=ell(x,y+217,z-192,183,91,86)
    return blend(blend(cheek,blend(crown,brow,20),22),jaw,14)
implicit("Cheeks and brow",(-254,-361,75),(255,114,450),3.2,headfield,leaf,skull,2.9)

from functools import lru_cache
@lru_cache(None)
def front(x,z):
    a,b=-396,-126
    for _ in range(14):
        y=(a+b)/2
        if headfield(x,y,z)>0:a=y
        else:b=y
    return a

# Rounded triangular ears with a recessed salmon inset.
for side in [-1,1]:
    def ear(t,a):
        w=(1-t)**.57*min(1,.02+t*7)
        x=side*(105+60*t+82*w*cos(a))
        y=-103+34*t+79*w*sin(a)+21*w*cos(a)
        z=299+194*t
        return x,y,z
    rings("Pinna",ear,leaf,skull,56,56,2.6,side<0)
    def inlay(t,a):
        u=.20+.71*t
        half=.91*min(1,sqrt(max(.001,t*7)),sqrt(max(.001,(1-t)*3)))
        x,y,z=ear(u,1.5*pi+half*cos(a))
        return x,y-.80+1.07*sin(a),z
    rings("Inner velvet",inlay,pink,skull,40,38,1.15,side<0)

def torso(x,y,z):
    x=np.abs(x)
    spine=ell(x,y-60,z-127,159,218,130)
    chest=ell(x,y+76,z-103,192,135,99)
    arm=ell(x-126,y+111,z-73,82,127,68)
    wrist=ell(x-109,y+194,z-51,89,87,46)
    paw=ell(x-107,y+241,z-46,87,65,43)
    for toe in (-1,0,1):
        paw=blend(paw,ell(x-107-toe*50,y+272-abs(toe)*11,z-34,35,44,33),9)
    core=blend(spine,chest,46)
    return blend(core,blend(arm,blend(wrist,paw,20),18),11)
implicit("Torso and folded paws",(-241,-345,-22),(241,310,286),3.1,torso,leaf,body,2.9)
for side in [-1,1]:
    def thigh(x,y,z):
        x=x*side
        hip=ell(x-121,y-126,z-93,93,127,97)
        heel=ell(x-136,y-42,z-37,63,97,39)
        for i in (-1,0,1):
            heel=blend(heel,ell(x-131-39*i,y+28-6*abs(i),z-29,26,42,28),6)
        return blend(hip,heel,11)
    implicit("Folded hind leg",(-230,-86,-19),(230,270,207),3.1,thigh,leaf,body,2.45)

def paw_front(x,z):
    near,far=-329,-244
    for _ in range(13):
        mid=(near+far)/2
        if torso(x,mid,z)>0:near=mid
        else:far=mid
    return near
for side in (-1,1):
    for base in (81,132):
        def toes(t):
            x=side*(base+6-12*t)
            z=8+38*t
            return x,paw_front(x,z)-1,z
        line("Toe fold",toes,lambda t:1.85*max(.01,sin(pi*t)**.52),crease,body)


# A thick, softly hooked tail rising from the rump.
def catmull(keys,t):
    u=t*(len(keys)-1)
    i=min(int(u),len(keys)-2);r=u-i
    a,b,c,d=[Vector(keys[max(0,min(len(keys)-1,k))]) for k in (i-1,i,i+1,i+2)]
    return b+.5*r*((c-a)+r*((2*a-5*b+4*c-d)+r*(-a+3*b-3*c+d)))
def tail(t,a):
    keys=[(0,218,70),(-12,285,72),(-17,319,128),(0,323,185),(26,311,240),(23,287,308),(1,273,343),(-41,279,357),(-78,282,351)]
    p=catmull(keys,t)
    d=(catmull(keys,min(1,t+.001))-catmull(keys,max(0,t-.001))).normalized()
    b=d.cross(Vector((.4,-1,.48))).normalized()
    c=d.cross(b)
    rad=(46-9*t)*sqrt(max(.0001,1-max(0,(t-.842)/.158)**2))
    return p+rad*(cos(a)*b+sin(a)*c)
rings("Hooked tail",tail,leaf,body,108,40,2.1)

# Lips follow an arcing capsule, with two lobes and a dark closed seam.
def grin(x):return 161+29*(x/162)**2+9*(x/162)**6
def lips(t,a):
    x=191*sin(pi*(t-.5)*.9999)
    r=29*sqrt(max(.0001,1-(max(0,abs(x)-162)/29)**2))
    u=max(0,abs(x)-149)
    z=grin(min(149,abs(x)))+(.549*u-.0064*u*u if u>0 else 0)+r*cos(a)
    protrusion=.70-.12*exp(-(cos(a)*4)**2)
    return x,front(x,z)-5.8+r*sin(a)*protrusion,z
rings("Double lip",lips,lip,mouth,176,44,2.65,True)
def seam(t):
    x=328*(t-.5)
    z=grin(x)
    return x,front(x,z)-23.4,z
line("Mouth seam",seam,2.25,ink,mouth,112)
for sign in [-1,1]:
    def trim(t):
        x,y,z=lips(t,0 if sign==1 else pi)
        return x,y-2.3,z
    line("Lip border",trim,1.72,ink,mouth,148)

# Each eye is a convex white lenticular surface with inset black pupils. The
# shaped eyelids are actual meshes with their own folds, including in profile.
for side in [-1,1]:
    label="L" if side<0 else "R"
    eye=group("Eye "+label);eye.parent=skull
    def top(u):return 300+14*sin(u*pi*1.14)-5*u
    def bottom(u):return 278-20*sin(pi*u)+9*u**3
    def lens(x,z):
        u=min(1,max(0,x/179))
        v=min(1,max(0,(z-bottom(u))/max(1,top(u)-bottom(u))))
        return front(x,z)-6-11*max(0,1-((u-.46)*1.82)**2)-2.0*4*v*(1-v)
    # Parametric front grid, with the pupil's edges clipped to the eye opening.
    def grid(name,fn,material,cols=64,rows=18):
        pts=[fn(i/cols,j/rows) for i in range(cols+1) for j in range(rows+1)]
        quads=[]
        for i in range(cols):
            for j in range(rows):
                k=i*(rows+1)+j
                q=(k,k+rows+1,k+rows+2,k+1)
                quads.append(q if side>0 else q[::-1])
        return mesh(name,pts,quads,material,eye)
    def sclera(u,v):
        x=.45+178*u
        z=bottom(u)*(1-v)+top(u)*v
        return side*x,lens(x,z),z
    glass=grid("Sclera "+label,sclera,white)
    # Seal the eye into the front of the skull instead of leaving a floating card.
    for end in [0.,1.]:
        def sidewall(t,v):
            x,y,z=sclera(end,v)
            return x,y+29*t,z
        grid("Eye corner",sidewall,crease,10,8)
    for v in [0.,1.]:
        def rim(t,w):
            x,y,z=sclera(t,v)
            return x,y+30*w,z
        grid("Eye socket",rim,leaf,56,6)

    def iris(u,v):
        x=82+41*sin((u-.5)*pi)
        half=41*cos((u-.5)*pi)
        z0=max(bottom(x/179),281-half)
        z1=min(top(x/179),281+half)
        z=z0+(z1-z0)*v
        return side*x,lens(x,z)-1.3,z
    grid("Black pupil "+label,iris,pupil)
    for dx,z,r in [(-12,293,5.6),(15,291,5),(13,275,2.3)]:
        x=82+dx*side
        oval("Glint "+label,(side*x,lens(x,z)-2,z),(r,2,r),light,eye,0)
    def band(t,a,upper):
        u=t*1.062 if upper else t
        x=.5+178*u
        rad=(10 if upper else 9)*min(1,sqrt(max(.0001,(1-t)*18)),.02+t*29)
        z=(top(u)+7 if upper else bottom(u)-6)+rad*cos(a)
        return side*x,lens(x,top(u) if upper else bottom(u))+5+rad*1.72*sin(a),z
    for upper in (False,True):
        rings(("Upper lid " if upper else "Lower lid ")+label,lambda t,a:band(t,a,upper),leaf,eye,84,24,1.8,side>0)
        def edge(t):
            u=t
            x=.45+178*u
            z=top(u) if upper else bottom(u)
            return side*x,lens(x,z)-7,z
        line("Lid edge",edge,1.8,ink,eye,80)
    def border(t):
        x=.35
        z=bottom(0)+t*(top(0)-bottom(0))
        return side*x,lens(x,z)-1,z
    line("Tear duct",border,1.4,ink,eye)
    def ridge(t):
        x=3+185*t
        u=x/179
        z=top(u)+16
        return side*x,lens(x,top(u))-2,z
    line("Upper fold",ridge,lambda t:1.85*max(.01,sin(pi*t)**.36),crease,eye,80)
    for num in range(3):
        def wrinkle(t):
            if num==0:x=178*t;z=337+20*sin(pi*t*1.23)-7*t
            if num==1:x=165*t;z=359+34*sin(pi*t*.98)-11*t
            if num==2:x=24+77*t;z=243-16*sin(pi*t*.58)
            return side*x,front(x,z)-.75,z
        line("Fold "+label,wrinkle,lambda t:(1.6 if num!=2 else 1.25)*max(.009,sin(pi*t)**.52),crease,eye,60)
    def bridge(t):
        z=315+100*t
        return side*.6,front(.6,z)-.32,z
    if side==1:line("Between brows",bridge,lambda t:1.42*max(.01,sin(pi*t)**.4),crease,eye)
    def corner(t):
        x=161+7*t
        z=201-6*t
        return side*x,front(x,z)-24,z
    line("Smile corner",corner,1.85,ink,mouth)

# A separate ink shell has inward winding; in glTF its single-sided material
# hides front surfaces. Blender's Cycles needs an explicit transparent back.
contour=mat('Silhouette','121506')
contour.use_backface_culling=True
for obj in list(model.objects):
    if 'ink_width' not in obj:continue
    d=obj.data
    vs=np.empty(3*len(d.vertices),np.float32);ns=vs.copy()
    d.vertices.foreach_get("co",vs);d.vertices.foreach_get("normal",ns)
    geo=d.copy()
    geo.name='Ink '+d.name
    geo.vertices.foreach_set("co",vs+ns*unit*obj['ink_width'])
    geo.flip_normals()
    geo.materials.clear();geo.materials.append(contour)
    shell=bpy.data.objects.new(geo.name,geo)
    model.objects.link(shell);shell.parent=obj;shell.visible_shadow=False;shell.visible_diffuse=False;shell.visible_glossy=False

if not proof:
    bpy.ops.export_scene.gltf(filepath=str(out/'PepeCat.glb'),export_format='GLB',export_animations=False,export_yup=True)
n=contour.node_tree.nodes
l=contour.node_tree.links
mix=n.new('ShaderNodeMixShader')
transparent=n.new('ShaderNodeBsdfTransparent')
geometry=n.new('ShaderNodeNewGeometry')
l.new(geometry.outputs['Backfacing'],mix.inputs[0])
l.new(n['Principled BSDF'].outputs[0],mix.inputs[1])
l.new(transparent.outputs[0],mix.inputs[2])
l.new(mix.outputs[0],n['Material Output'].inputs['Surface'])
def aim(obj,p,goal):
    obj.location=Vector(p)*unit
    obj.rotation_euler=(Vector(goal)*unit-obj.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,p,watts,size,color):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=watts;data.shape='DISK';data.size=size*unit;data.color=color
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    aim(obj,p,(0,0,200))
lamp('Key',(-460,-650,810),115,680,(1,.96,.80))
lamp('Fill',(450,-440,410),50,660,(.94,1,.95))
lamp('Rim',(-230,380,650),80,490,(1,.94,.52))
lamp('Bounce',(0,-660,110),48,700,(1,.94,.8))
def camera(name,theta):
    data=bpy.data.cameras.new(name)
    data.type='ORTHO'
    data.ortho_scale=unit*816
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    aim(obj,(1800*sin(theta),-1800*cos(theta),338),(0,0,235))
    return obj
views=[camera('Front',0),camera('ThreeQuarter',.87),camera('Back',pi),camera('Side',pi/2)]
scene.camera=views[1]
scene.render.resolution_x=880 if proof else 1512
scene.render.resolution_y=694 if proof else 1192
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.type="SOLID"
            space.shading.color_type="MATERIAL"
            space.shading.show_backface_culling=True
            space.shading.light="STUDIO"
            space.region_3d.view_distance=4.7
            space.region_3d.view_location=Vector((0,0,.98))
            space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective="ORTHO"
if not proof:bpy.ops.wm.save_as_mainfile(filepath=str(out/'PepeCat.blend'))
for camera in views:
    scene.camera=camera
    scene.render.filepath=str(out/(camera.name+'.png'))
    bpy.ops.render.render(write_still=True)
