"""Articulated cat limbs, recessed pinnae and gaze controls, in glTF axes."""
from math import pi, sin, cos, sqrt
import numpy as np
from scipy.spatial.transform import Rotation

def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)

def unit(v):
    return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))

def ellipse(x,y,z,r,h,d):
    return (np.sqrt((x/r)**2+(y/h)**2+(z/d)**2)-1)*min(r,h,d)

def union(a,b,r):
    return np.minimum(a,b)-np.maximum(0,r-np.abs(a-b))**2/(4*r)

def field_mesh(lo,hi,step,field):
    """Surface nets, with field normals, for smooth scalloped paws and trunk."""
    shape=np.ceil((np.array(hi)-lo)/step).astype(int)+1
    coords=np.ogrid[tuple(slice(0,int(n)) for n in shape)]
    f=field(*[np.float32(a*step+b) for a,b in zip(coords,lo)])
    neg=f<0
    indices=np.full(shape,-1,dtype='i4')
    cells=[];points=[]
    for i,e in enumerate(np.eye(3,dtype=int)):
        assert not neg.take([0,-1],axis=i).any()
        p=np.argwhere(np.diff(neg,axis=i))
        v=f[tuple(p.T)]
        t=v/(v-f[tuple((p+e).T)])
        points.append(p+t[:,None]*e)
        a,b=np.roll(e,1),np.roll(e,2)
        q=np.stack([p,p-a,p-a-b,p-b],1)
        q[v>0]=q[v>0,::-1]
        cells.append(q)
    q=np.concatenate(cells)
    indices[tuple(q.reshape(-1,3).T)]=1
    active=np.where(indices==1)
    indices[active]=np.arange(len(active[0]))
    faces=indices[tuple(q.transpose(2,0,1))]
    flat=faces.ravel()
    sums=np.column_stack([np.bincount(flat,weights=np.repeat(col,4)) for col in np.concatenate(points).T])
    p=sums/np.bincount(flat)[:,None]*step+lo
    normals=unit(np.column_stack([field(*(p+d).T)-field(*(p-d).T) for d in np.eye(3)*(.43*step)]))
    return p,normals,faces[:,[0,1,2,0,2,3]].reshape(-1,3)

def grid(p,closed=True):
    rows,cols,_=p.shape
    ids=np.arange(rows*cols).reshape(rows,cols)
    if closed:ids=np.column_stack([ids,ids[:,0]])
    v=ids[:-1,:-1].ravel();w=ids[:-1,1:].ravel()
    return np.column_stack([v,w,w+cols,v,w+cols,v+cols]).reshape(-1,3)

def normals_for(p,faces):
    v=p[faces]
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    out=np.zeros_like(p)
    for col in faces.T:np.add.at(out,col,n)
    return unit(out)

def sleeve(origin,upper,lower,w,r,end_width):
    # Continuous surface over the hinge, with extra rings across the elbow.
    s=np.linspace(-pi/2+.001,0,9)
    length=upper+lower
    centers=np.linspace(0,length,34)[1:-1]
    shaft=w+(r-w)*smooth(0,upper,centers)+(end_width-r)*smooth(upper,length,centers)
    y=np.r_[-w*np.sin(s),-centers,-length+end_width*np.sin(s[::-1])]
    radius=np.r_[w*np.cos(s),shaft,end_width*np.cos(s[::-1])]
    a=np.arange(28)*2*pi/28
    p=np.stack([radius[:,None]*np.cos(a),np.broadcast_to(y[:,None],(len(radius),28)),radius[:,None]*np.sin(a)],axis=-1)
    f=grid(p)
    p=p.reshape(-1,3)+origin
    return p,normals_for(p,f),f

def paw_field(x,y,z):
    # One rigid mitten: the toe seams and pads cannot drift when the elbow bends.
    heel=ellipse(x,y-.171,z+.042,.213,.166,.228)
    ball=ellipse(x,y-.151,z-.046,.271,.15,.184)
    paw=union(heel,ball,.06)
    for k in (-1,0,1):
        toe=ellipse(x-.173*k,y-.127,z-.154+.042*abs(k),.113,.124,.164)
        paw=union(paw,toe,.024)
    return paw

def paws(front):
    v,n,f=field_mesh([-.33,-.045,-.31],[.33,.4,.37],.016,paw_field)
    if not front:
        v*=np.array([.90,1,.91])
    return v-[0,.16,0],n,f

def ears(side):
    # Nested triangular rings. The front rolls over a lip then recedes into the bowl.
    anchors=np.array([[.635,1.993],[.705,1.96],[.782,1.74],[.79,1.45],[.74,1.315],
                      [.55,1.37],[.265,1.53],[.304,1.71],[.474,1.89]])
    outline=[]
    for i in range(len(anchors)):
        a,b,c,d=[anchors[k%len(anchors)] for k in (i-1,i,i+1,i+2)]
        for t in np.arange(8)/8:
            outline.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d))))
    center=np.array([.59,1.686])
    ray=np.asarray(outline)-center
    # (fractional radius, height above base plane)
    profile=[(.002,-.17),(.28,-.16),(.55,-.135),(.79,-.099),(.94,-.059),
             (1,.011),(.979,.064),(.925,.102),(.852,.12),(.8,.113),
             (.764,.09),(.73,.052),(.68,.011),(.55,-.034),(.39,-.066),(.22,-.087),(.001,-.093)]
    points=[]
    for r,d in profile:
        x,y=(center+r*ray).T
        z=.59-.45*(x-.59)-.54*(y-1.686)+d
        points.append(np.stack([side*x,y,z],axis=1))
    v=np.array(points)
    f=grid(v)
    if side<0:f=f[:,::-1]
    p=v.reshape(-1,3)
    n=normals_for(p,f)
    # Check winding of the hollow face, then keep shared normals across the colors.
    if n[-len(ray):,2].mean()<0:
        n=-n;f=f[:,::-1]
    for mat,start,end in [(9,0,9),(14,9,16)]:
        a=start*len(ray);b=(end+1)*len(ray)
        yield mat,p[a:b],n[a:b],f[2*a:2*end*len(ray)]-a

def rebuild(add,tufts,rest,index):
    def solid(mat,name,p,n,f,rim=.009,fur=True):
        add(mat,name,p,n,f)
        if rim:add(0,name,p+n*rim,-n,f[:,::-1])
        if fur:add(10,name,*tufts(name,p,n,f))
    def torso(x,y,z):
        core=union(ellipse(x,y-.517,z+.22,.658,.507,.913),
                   ellipse(x,y-.452,z-.323,.651,.402,.492),.16)
        return union(core,ellipse(np.abs(x)-.434,y-.466,z+.586,.357,.389,.467),.115)
    solid(9,'ChestBody',*field_mesh([-.89,-.08,-1.23],[.89,1.14,.94],.033,torso))
    front=paws(True);back=paws(False)
    for side,k in [(-1,'L'),(1,'R')]:
        for mat,p,n,f in ears(side):
            add(mat,'Pinna'+k,p,n,f)
            if mat==9:
                add(0,'Pinna'+k,p+.009*n,-n,f[:,::-1])
                add(10,'Pinna'+k,*tufts('Pinna'+k,p,n,f))
        solid(9,'Arm'+k,*sleeve(rest[index['Shoulder'+k]],.335,.524,.254,.201,.151),rim=.005)
        solid(9,'Leg'+k,*sleeve(rest[index['Thigh'+k]],.371,.425,.289,.227,.15),rim=.005)
        for bone,(p,n,f) in [('Paw',front),('Hock',back)]:
            name=bone+k
            center=rest[index[name]]
            solid(9,name,p+center,n,f,rim=.006)
            for j in (-1,1):
                # Short ink arcs along the natural clefts between toes.
                u=np.linspace(0,1,16)
                xx=j*(.087+.009*np.sin(pi*u))
                yy=.043+.134*u
                # Intersection of the crease between adjacent toe ellipsoids.
                inner=np.full_like(xx,.08)
                outer=np.full_like(xx,.34)
                for _ in range(11):
                    mid=(inner+outer)/2
                    solid_toe=paw_field(xx,yy,mid)<0
                    inner=np.where(solid_toe,mid,inner)
                    outer=np.where(solid_toe,outer,mid)
                zz=inner+.002
                if bone=='Hock':xx*=.90;zz*=.91
                pts=np.column_stack([xx,yy-.16,zz])+center
                a=np.arange(8)*pi/4
                nn=np.column_stack([np.cos(a),np.zeros(8),np.sin(a)])
                v=pts[:,None,:]+nn[None,:,:]*(.006*np.sin(pi*u)**.55)[:,None,None]
                add(3,name,v.reshape(-1,3),np.tile(nn,(len(u),1)),grid(v))

def add_joints(joint):
    for s,k in [(-1,'L'),(1,'R')]:
        joint('Shoulder'+k,(s*.465,.514,.35))
        joint('Elbow'+k,(s*.465,.179,.35))
        joint('Paw'+k,(s*.43,.16,.996))
        joint('Pads'+k,(s*.43,.027,1.06),'Paw'+k)
        joint('Thigh'+k,(s*.464,.459,-.565))
        joint('Knee'+k,(s*.464,.088,-.565))
        joint('Hock'+k,(s*.504,.16,-.17))
        joint('BendArm'+k,(s*.465,.179,.35))
        joint('BendLeg'+k,(s*.464,.088,-.565))
        for i,x in enumerate(EYE_X):
            for row,h in enumerate((1.04,1.25)):
                joint(f'Gaze{k}{i}_{row}',(s*x,h,1.18),'Blink'+k)

EYE_X=np.linspace(.162,.495,10)

def eye_skin(x,y,side,put):
    t=(np.abs(x)-EYE_X[0])/(EYE_X[1]-EYE_X[0])
    t=np.clip(t,0,len(EYE_X)-1)
    for i in range(len(EYE_X)):
        v=np.clip((y-1.04)/.21,0,1)
        col=np.maximum(0,1-np.abs(t-i))
        put(f'Gaze{side}{i}_0',col*(1-v))
        put(f'Gaze{side}{i}_1',col*v)

def eye_surface(x):
    # Evaluate the original sculpt's lens at each column, staying under the eyelids.
    u=x/.716
    top=(300+14*np.sin(u*pi*1.14)-5*u)*.004
    bottom=(278-20*np.sin(pi*u)+9*u**3)*.004
    return top,bottom

def lens_z(x,y):
    # Solve the same smooth union as the original cheek / brow sculpt.
    u=x/.716
    lo=np.full_like(x,.48);hi=np.full_like(x,1.57)
    for _ in range(14):
        z=(lo+hi)*.5
        cheek=ellipse(x,y-.948,z-.46,.936,.572,.732)
        dome=ellipse(x,y-1.124,z-.38,.816,.504,.668)
        brow=ellipse(x-.276,y-1.212,z-.616,.54,.508,.572)
        jaw=ellipse(x,y-.768,z-.868,.732,.344,.364)
        f=union(union(cheek,union(dome,brow,.08),.088),jaw,.056)
        lo=np.where(f<0,z,lo)
        hi=np.where(f>=0,z,hi)
    return lo+.024+.044*(1-((u-.46)*1.82)**2)

base_top,base_bottom=eye_surface(EYE_X)
base_z=(lens_z(EYE_X,base_bottom),lens_z(EYE_X,base_top))

def gaze(action,t,names,tr,sc):
    def glance(a,b,c,d):
        return smooth(a,b,t)*smooth(d,c,t)
    # Short eye leads, longer fixation, then gaze returns before the next head turn.
    a=2*pi*t
    x=0.
    if action=='Idle':x=-.106*glance(.022,.055,.184,.258)+.109*glance(.445,.493,.678,.759)
    elif action=='IdleListen':x=.11*glance(.054,.095,.44,.6)-.065*glance(.62,.66,.72,.81)
    elif action=='IdleTail':x=.115*glance(.15,.22,.55,.78)
    elif action=='IdlePaws':x=.072*glance(.07,.16,.61,.78)
    elif action=='IdleDoze':x=-.09*glance(.73,.78,.84,.94)
    elif action=='Read':x=.085*sin(6*pi*t)*glance(.18,.27,.77,.85)
    elif action=='Sit':x=.113*glance(.113,.157,.301,.363)-.09*glance(.607,.645,.777,.829)
    elif action in ('Held','Squirm'):x=.092*glance(.132,.214,.52,.611)
    elif action=='Sniff':x=.087*sin(a+.31)*glance(0,.078,.91,1)
    elif action in ('Ball','Mouse','Butterfly'):
        x=.101*glance(0,.067,.915,1)*({'Ball':cos(3*a+.32),'Mouse':sin(2*a+.2),'Butterfly':sin(a+.34)}[action])
    elif action=='Sneak':x=-.071*glance(.07,.19,.46,.698)
    if abs(x)<1e-6:return
    top,bot=base_top,base_bottom
    for sign,k in [(-1,'L'),(1,'R')]:
        shifted=EYE_X+sign*x
        up,lo=eye_surface(shifted)
        ratio=(up-lo)/(top-bot)
        dz_lo=lens_z(shifted,lo)-base_z[0]
        dz_hi=lens_z(shifted,up)-base_z[1]
        for row,h in enumerate((1.04,1.25)):
            ix=[names[f'Gaze{k}{i}_{row}'] for i in range(len(EYE_X))]
            tr[ix,0]+=x
            tr[ix,1]+=lo+(h-bot)*ratio-h
            tr[ix,2]+=dz_lo+(h-bot)/(top-bot)*(dz_hi-dz_lo)+.009*min(1,abs(x)/.05)

# t=0 is the first front contact for walking; for the gallop it is the rear strike.
# Frames, distance per frame in sprite widths, stance duty, toe clearance, chest lift.
GAITS={
    'Walk': (56,.0046,.596,.149,.352),
    'Run': (32,.0164,.235,.232,.34),
    'Sneak':(80,.00198,.697,.083,.169),
}
FPS=60
TURN_FRAMES=24
STOPS=8
RAMPS={'Walk':(30,24),'Run':(24,20),'Sneak':(32,28)}

def gait(name,t,local,ids,tr,rot,scale):
    frames,rate,duty,height,rise=GAITS[name]
    stride=frames*rate*3.752/sin(67*pi/180)
    fast=name=='Run'
    low=name=='Sneak'
    a=t*2*pi
    def setbone(k,d=(0,0,0),e=(0,0,0),size=(1,1,1)):
        i=ids[k]
        tr[i]=local[i]+d;rot[i]=e;scale[i]=size
    setbone('Root',(0,0,.066 if fast else 0))
    if fast:
        # Rotary gallop. Hind push, extended flight, front catch, gathered flight.
        # Two distinct heights per cycle; the rib cage and the pelvis load half a beat apart.
        extension=cos(a-2*pi*.426)
        load=cos(2*a-4*pi*.155)
        lead=sin(a-.044)
        suspension=(.5+.5*cos(2*a-4*pi*.411))**2
        chest=.341-.075*load+.083*lead+.086*suspension
        pelvis=.338-.077*load-.086*lead+.079*suspension
        spine=.125*extension
        twist=3.3*sin(a+.64)
        side=.033*sin(a-1.05)
        lift=.319-.062*cos(2*a-4*pi*.22)+.097*sin(a-.48)+.082*(.5+.5*cos(2*a-4*pi*.455))**2
        setbone('Chest',(side,chest,spine*.85),(-10*lead-4*extension,twist,2.7*lead),
                (1-.042*extension,1-.064*extension,1+.052*extension))
        setbone('Hip',(-.65*side,pelvis,-.068-spine),(-9*lead+11*extension,-twist,2.4*lead),
                (1-.042*extension,1-.053*extension,1+.055*extension))
        setbone('Head',(.44*side,lift,.042+.094*cos(a-2*pi*.48)),
                (1-5.8*sin(a-.53)+2.6*load,16+2.3*cos(a),-2.9*cos(a-.68)))
    else:
        # Lateral sequence walk. Shoulder and hip crests pass through opposite arcs.
        # The supporting side rises over its planted leg, with the head trailing the sternum.
        power=.6 if low else 1
        side=power*.062*sin(a-.46)
        twist=power*4.1*cos(a-.37)
        strideWave=cos(2*a-.87)
        chest=rise-power*.044*strideWave
        pelvis=rise+power*.040*cos(2*a-.99)
        spine=power*.032*sin(2*a-.17)
        setbone('Chest',(side,chest,spine),(-2.65*strideWave,twist,4.15*sin(a-.55)*power))
        setbone('Hip',(-.85*side,pelvis,-.078-.6*spine),(2.9*strideWave,-.85*twist,-3.9*sin(a-.12)*power))
        setbone('Head',(.63*side,rise-(.119 if low else .009)-power*.026*cos(2*a-1.69),
                        (.043 if low else -.049)+.042*power*sin(2*a-1.14)),
                ((3 if low else -3)+power*2.95*sin(2*a-1.09),13-2.75*cos(a-.82),2.3*power*sin(a-1.23)))
    for i,(sign,k) in enumerate([(-1,'L'),(1,'R')]):
        for front in [True,False]:
            if fast:
                contact=(.502 if front else 0)+i*.087
            else:
                contact=(0 if front else -.214)+i*.5
            p=(t-contact)%1
            u=max(0,(p-duty)/(1-duty))
            # C2 contact: position and ground speed match exactly at both ends.
            # Forward recovery is faster after paw roll, then slows to place the toes.
            recovery=u-sin(2*pi*u)/(2*pi)
            bias=(-.035 if front else .026) if not fast else (.056 if front else -.045)
            recovery+=bias*sin(pi*u)**4
            travel=stride*(duty/2-p+recovery)
            roll=sin(pi*u)**2
            lift=height*roll*(1+(.31 if front else .23)*sin(2*pi*u))
            # Leave via the toes, flex the wrist under the elbow, then open out.
            pitch=roll*((30 if front else 25)*cos(1.26*pi*u)+9)
            clearance=lift+.056*roll
            if fast:
                # Reach farther at full extension. Bring the paws in under the belly on recovery.
                reach=(.103 if front else .138)*sin(2*pi*u)*roll
                travel+=reach
                # Reach out in the airborne phase; fold the wrist underneath the
                # chest in the gathered phase, before making the next contact.
                open_arc=sin(pi*smooth(0,.46,(1-u if front else u)))**2
                travel+=(.098 if front else -.176)*open_arc
                clearance+=.103*open_arc
                pitch+=(-17 if front else 25)*open_arc
                clearance+=.054*suspension*smooth(0,.123,min(u,1-u))+.017*roll
                pitch+=roll*8*cos(pi*u)
            lane=sign*((.033 if front else .026)*roll)
            if fast:
                # At collection the rear feet pass outside the wrists.
                lane+=sign*(-.081 if front else .145)*roll
                lane+=sign*(-.055 if front else .076)
                travel+=(.106 if front else -.104)+(.058 if front else -.043)*roll
            elif not low:
                travel+=.051 if front else -.047
            if front:
                setbone('Shoulder'+k,(.82*side-.012*sign,chest-.037-.046*cos(2*pi*(p-.11)),
                                    .095+.395*travel+.48*spine))
                setbone('Paw'+k,(-.04*sign+lane,clearance,travel-.384),
                        (pitch,sign*roll*6,-sign*roll*7))
            else:
                setbone('Hock'+k,(-.086*sign+lane,clearance,travel-.358),
                        (pitch,sign*roll*4,-sign*roll*5))
        # Inertia on the tips follows head pitch rather than matching it frame for frame.
        lag=2*a-.68-.13*sign
        setbone('Ear'+k,e=((12 if fast else 1)+(6.1 if fast else 2.3)*sin(lag),2.5*sign*cos(a),
                            -sign*((21 if fast else 9 if low else 3)+2.9*sin(lag-.52))))
    for j in range(5):
        # Root carries the pelvis, tip catches up several frames later.
        w=a-j*.58
        if fast:
            pitch=(-10,-8,-1,7,9)[j]+4*sin(2*a-j*.58-.56)
            curl=(-10,-5,5,11,8)[j]+3.4*sin(w-.72)
        else:
            pitch=(-6,-1,1,5,8)[j]+(2.4 if low else 3.2)*sin(w-.43)
            curl=(-11,-5,3,9,8)[j]+(2.4 if low else 5.6)*sin(w-1.15)
        setbone('Tail'+str(j),e=(pitch,2.7*cos(w+.58),curl))

def swing_quat(direction):
    # Minimal swing that takes a segment's bind axis (-Y) to the solved axis.
    x,y,z=unit(direction)
    if y>.99999:return [1.,0.,0.,0.]
    return unit(np.array([-z,0,x,1-y]))

def solve(name,t,local,ids,tr,rot,scale,quats):
    climbing=name in ('Reach','Climb','Mount')
    # Continuously blend into a lateral pole as the spine comes upright.
    climb=float(smooth(.015,.80,-rot[ids['Hip'],0]/60)) if climbing else 0.
    # Original curves specify targets, not a licence to scale a paw. The two
    # fixed-length links fold in a plane controlled by an elbow/knee pole.
    for s,k in [(-1,'L'),(1,'R')]:
        for front in (True,False):
            if front:
                upper,lower,end='Shoulder'+k,'Elbow'+k,'Paw'+k
                a,b=.335,.524
                anchor=tr[ids[upper]].copy()
                if name not in GAITS:
                    anchor[1]+=.32*(tr[ids['Chest'],1]-local[ids['Chest'],1])
                if name in ('Lift','Held','Squirm','Fall','Land'):
                    anchor[1]+=.035*(tr[ids['Chest'],1]-local[ids['Chest'],1])
            else:
                upper,lower,end='Thigh'+k,'Knee'+k,'Hock'+k
                a,b=.371,.425
                anchor=local[ids[upper]]+tr[ids['Hip']]-local[ids['Hip']]
                if name in GAITS:
                    # The pelvis rolls over each hind leg. Follow the thigh in
                    # swing so the knee never locks at the end of a long reach.
                    anchor[2]+=.29*(tr[ids[end],2]+.528)
                    anchor[1]-=.037
                if climbing:anchor+=np.array([0.,-.034,.224])*climb
                if name=='Scratch' and k=='R':
                    anchor[2]+=.08*smooth(.16,.68,tr[ids[end],1])
            target=tr[ids[end]].copy()
            angle=rot[ids[end]]
            if name not in GAITS:
                # Restrict the reach of gestures authored on the old elastic mesh.
                if front:
                    target[2]=.996+np.clip(target[2]-.996,-.51,.268)
                    if name in ('Held','Lift','Squirm','Fall','Land'):
                        hang=max(0,min(1,(tr[ids['Chest'],1]-.43)/.78))
                        target[2]-=.082*hang
                        target[1]+=.057*hang
                    if name=='Read':
                        target[2]=min(tr[ids[end],2],1.659)
                        anchor[2]+=.42*max(0,target[2]-.996)
                    if name=='Stretch':
                        anchor[2]+=max(0,target[2]-.996)*.57
                    if name in ('Wave','Wash','Butterfly','Beg','Dance'):
                        alpha=np.clip((target[1]-.16)*1.9,0,1)
                        anchor[2]+=.15*alpha
                elif name=='Scratch' and k=='R':
                    target=local[ids[end]]+(target-local[ids[end]])*[.81,1.02,.98]
                    anchor[2]+=.12*(target[1]-.16)
            # Foot ball stays rigid and the socket sits a little behind the toes.
            socket=Rotation.from_euler('xyz',angle,degrees=True).apply([0,.035,-.138 if front else -.111])
            ankle=target+socket
            delta=ankle-anchor
            length=max(1e-6,np.linalg.norm(delta))
            axis=delta/length
            reach=np.clip(length,abs(b-a)+.014,a+b-.006)
            # Slide the scapula along the ribs for the last bit of reach.
            anchor+=axis*np.clip(length-reach,-.085,.132)
            ankle=anchor+axis*reach
            along=(a*a-b*b+reach*reach)/(2*reach)
            radius=sqrt(max(0,a*a-along*along))
            if front:
                pole=np.array([s*.29,-max(0.,axis[2]),min(-.28,axis[1])])
                if name in ('Wave','Wash','Butterfly','Dance','Beg','Read'):
                    pole[0]+=s*1.3*smooth(.35,.73,target[1])
            else:
                # Keep the knee lateral when the back foot lifts to scratch.
                outward=.53+1.37*smooth(.16,.50,target[1]) if name=='Scratch' and k=='R' else .53
                if name in GAITS:outward=.36+.55*smooth(.19,.44,target[1])
                pole=np.array([s*outward,-.32,1.42])
            if climbing:
                lateral=np.array([s*.79,-.8,-.27]) if front else np.array([s*.84,.48,.38])
                pole=(1-climb)*pole+climb*lateral
            perpendicular=unit(pole-np.dot(pole,axis)*axis)
            joint=anchor+along*axis+radius*perpendicular
            # If a crouch would push an elbow through the ground, rotate its
            # solution around the axis instead of stretching the upper arm.
            floor=.178 if front else .235
            if joint[1]<floor:
                circle=anchor+along*axis
                up=unit(np.array([0.,1.,0.])-axis[1]*axis)
                cross=np.cross(up,axis)
                if np.dot(cross,perpendicular)<0:cross=-cross
                f=np.clip((floor-circle[1])/max(1e-6,radius*up[1]),-1,1)
                joint=circle+radius*(up*f+cross*sqrt(1-f*f))
            tr[ids[upper]]=anchor;tr[ids[lower]]=joint;tr[ids[end]]=ankle-socket
            # Transport the upper frame through the bend to avoid forearm roll.
            bind=Rotation.from_quat(swing_quat(joint-anchor))
            u,v=unit(joint-anchor),unit(ankle-joint)
            arc=Rotation.from_quat(np.r_[np.cross(u,v),1+u@v])
            mid=ids[('BendArm' if front else 'BendLeg')+k]
            tr[mid]=joint
            quats[ids[upper]]=bind.as_quat()
            quats[mid]=(Rotation.from_rotvec(arc.as_rotvec()*.5)*bind).as_quat()
            quats[ids[lower]]=(arc*bind).as_quat()
            assert abs(np.linalg.norm(joint-anchor)-a)<1e-5 and abs(np.linalg.norm(ankle-joint)-b)<1e-5
