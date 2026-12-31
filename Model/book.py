"""Hardback with a shared hinge and two independently bound, flexible leaves."""
from math import pi, sin, cos
import numpy as np
from scipy.spatial.transform import Rotation

SEGMENTS=8
WIDTH=.594
LEAVES=('PageA','PageB')
BONES=('BookSpine','BookL','BookR')+tuple(
    prefix+str(i) for prefix in LEAVES for i in range(SEGMENTS+1))
TURNS=((.292,.458),(.563,.735))

def build(rounded,oval):
    # Paper faces are at local z=0. Both boards and both page blocks
    # extend OUT of the fan swept by the turning leaves, even when shut.
    rounded('BookSpine',17,(0,0,0),(.086,.414,.098),.085)
    for y in (-.34,-.281,.281,.34):
        rounded('BookSpine',12,(0,y,0),(.09,.012,.103),.011)
    for s,name in [(-1,'BookL'),(1,'BookR')]:
        rounded(name,17,(s*.321,0,.087),(.324,.414,.024),.018)
        rounded(name,18,(s*.314,0,.035),(.294,.389,.032),.015)
        for x in (.091,.589):
            rounded(name,12,(s*x,0,.112),(.006,.354,.003),.002)
        for y in (-.354,.354):
            rounded(name,12,(s*.34,y,.112),(.255,.006,.003),.002)
        # Gilt page edges and letterpress lines on the inside of the book.
        for z in (.025,.046):
            rounded(name,12,(s*.345,.39,z),(.249,.002,.002),.001)
        for j in range(7):
            rounded(name,15,(s*.332,.25-j*.078,.001),(.219-.025*(j%3),.007,.0015),.001)
    # Gold paw stamp and a ribbon bound into the bottom edge.
    oval('BookR',12,(.34,-.037,.114),(.106,.083,.009))
    for i in (-1,0,1):
        oval('BookR',12,(.34+i*.091,.104-.033*abs(i),.114),(.038,.055,.009))
    rounded('BookL',11,(-.205,-.447,.04),(.035,.075,.009),.005)
    for leaf in LEAVES:
        rounded(leaf,18,(WIDTH/2,0,0),(WIDTH/2,.375,.002),.0015)
        for j in range(7):
            rounded(leaf,15,(.331,.25-j*.078,-.0028),(.218-.025*(j%3),.006,.001),.0007)

def leaf_mesh(p,n,faces):
    # Split the long flat faces at every bend joint BEFORE binding. Cutting
    # only the silhouette would leave large triangles through the curled page.
    out=[];tri=[]
    for face in faces:
        v=np.hstack((p[face],n[face]))
        for seam in np.linspace(0,WIDTH,SEGMENTS+1)[1:]:
            if not len(v):break
            if v[:,0].min()>seam:continue
            left=[];right=[]
            for l,r in zip(v,np.roll(v,-1,axis=0)):
                if l[0]<=seam:left.append(l)
                if l[0]>=seam:right.append(l)
                if (l[0]-seam)*(r[0]-seam)<0:
                    q=l+(r-l)*((seam-l[0])/(r[0]-l[0]))
                    left.append(q);right.append(q)
            start=len(out)
            out.extend(left)
            for j in range(1,len(left)-1):tri.append((start,start+j,start+j+1))
            v=np.array(right) if np.any(v[:,0]>seam) else []
    v=np.array(out)
    return v[:,:3],v[:,3:],np.array(tri)

def bind(prefix,x,put):
    u=np.clip(x/WIDTH,0,1)*SEGMENTS
    for i in range(SEGMENTS+1):put(prefix+str(i),np.maximum(0,1-abs(u-i)))

def smooth(a,b,t):
    u=max(0,min(1,(t-a)/(b-a)))
    return u*u*(3-2*u)

def motion(t):
    open_amount=smooth(.067,.222,t)*smooth(.947,.81,t)
    size=max(.0001,smooth(.013,.132,t)*smooth(.995,.873,t))
    # Slow briefly as each leaf stands up, then let it fall onto the stack.
    turn=[smooth(l,r,t) for l,r in TURNS]
    turn=[v+.041*sin(2*pi*v) for v in turn]
    sweep=sum(sin(pi*v) for v in turn)
    # Rotate the complete book after opening it about its own vertical spine.
    # The pages tilt towards the reader. Keep the lower spine on the paws.
    angle=np.deg2rad(74-56*open_amount)
    tilt=33+2.5*sweep+1.5*sin(6*pi*t)*open_amount
    basis=Rotation.from_euler('YX',[16+2*sin(4*pi*t)*open_amount,tilt],degrees=True)
    origin=np.array([.193,.141+.284*size+.006*sweep,1.268+.222*size])
    return origin,basis,size,angle,turn

def pose(t,ids,tr,q,sc):
    origin,basis,size,angle,turn=motion(t)
    def bone(name,r,offset):
        i=ids[name]
        tr[i]=origin+basis.apply(offset)*size
        q[i]=(basis*r).as_quat()
        sc[i]=size
    bone('BookSpine',Rotation.identity(),np.zeros(3))
    for sign,name in [(-1,'BookL'),(1,'BookR')]:
        bone(name,Rotation.from_euler('y',angle*sign),np.zeros(3))
    # Integrate the tangent of an inextensible sheet from the gutter.
    # The outer edge leads the turn. Neither leaf ever resets between flips.
    for j,(name,progress) in enumerate(zip(LEAVES,turn)):
        lo=angle+(.109 if j==0 else .054)
        hi=pi-angle-(.054 if j==0 else .109)
        u=np.linspace(0,1,SEGMENTS+1)
        phase=progress+.64*progress*(1-progress)*(2*u-1)
        angles=lo+(hi-lo)*phase
        point=np.zeros(3)
        for k,theta in enumerate(angles):
            rot=Rotation.from_euler('y',theta)
            bone(name+str(k),rot,point-rot.apply([u[k]*WIDTH,0,0]))
            if k<SEGMENTS:
                mid=(theta+angles[k+1])*.5
                point+=WIDTH/SEGMENTS*np.array([cos(mid),0.,-sin(mid)])

def paw_target(t,side):
    origin,basis,size,angle,turn=motion(t)
    # Cup the boards at the fore-edge. Lift the right paw to catch the top
    # corner, then sweep inward and settle back on the outside of the cover.
    lift=sweep=0.
    if side>0:
        for l,r in TURNS:
            lift+=smooth(l-.066,l+.004,t)*smooth(r-.015,l+.047,t)
            sweep+=smooth(l-.019,l+.027,t)*smooth(l+.107,l+.05,t)
    hold=Rotation.from_euler('y',angle*side).apply(
        [side*(.644+.13*lift-.237*sweep),-.143+.584*lift,.166-.155*sweep])
    return origin+basis.apply(hold)*size,lift
