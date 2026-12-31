"""Curved lips and a skinned oral cavity, plus secondary motion after IK."""
from math import pi
from scipy.spatial.transform import Rotation
import numpy as np

def add_face(joint):
    for name in ('UpperLip','LowerLip'):
        joint(name,(0,.644,1.305),'Head')

def mouth(add,surface):
    # Use the profile of the original sculpt, including the upturned corners.
    # Each curve below shares the same vertices with the next one. At rest
    # the dark opening folds down into ONE narrow, curved smile.
    x=.764*np.sin(np.linspace(-pi/2,pi/2,161))
    a=np.abs(x)
    u=np.minimum(a,.596)/.648
    d=np.maximum(a-.596,0)
    smile=.644+.116*u**2+.036*u**6+.549*d-1.6*d*d
    radius=np.sqrt(np.clip(1-(np.maximum(a-.648,0)/.116)**2,0,1))
    influence=np.maximum(1-(a/.65)**2,0)**.85
    rim=.0095*np.maximum(1-(a/.671)**16,0)**.5
    depth=surface(x,smile)
    assert np.isfinite(depth).all()
    def line(y,z,top,bottom):
        return np.stack((x,y,z,top,bottom),axis=1)
    def band(mat,curves):
        data=np.stack(curves,axis=0)
        pts=data[:,:,:3]
        dx=np.gradient(pts,axis=1)
        dy=np.gradient(pts,axis=0)
        normals=np.cross(dx,dy)
        normals[normals[:,:,2]<0]*=-1
        normals/=np.maximum(np.linalg.norm(normals,axis=2,keepdims=True),1e-9)
        count=len(x)
        quads=np.arange((len(curves)-1)*count).reshape(-1,count)[:,:-1].ravel()
        tri=np.vstack((np.stack([quads,quads+1,quads+count],1),
                       np.stack([quads+1,quads+count+1,quads+count],1)))
        add(mat,'Smile',pts.reshape(-1,3),normals.reshape(-1,3),tri,
            data[:,:,3:].reshape(-1,2))
    inner={}
    for sign in (-1,1):
        def lip(v):
            dy=.116*radius*v+rim*(1-v)
            y=smile+sign*dy
            # Roll the front edge back into the cheek instead of leaving
            # a floating orange strip visible in three-quarter view.
            z=surface(x,y)+.024+radius*(.066+.014*np.sin(5*v))*np.sqrt(1-v*v)
            w=influence*(1-(.51 if sign>0 else .38)*v)
            return line(y,z,w if sign>0 else 0*w,w if sign<0 else 0*w)
        profile=[lip(v) for v in np.sin(np.linspace(0,pi/2,17))]
        inner[sign]=profile[0]
        band(8,profile)
        border=profile[-1].copy()
        border[:,1]+=sign*.009*radius
        border[:,2]-=.035
        band(5,[profile[-1],border])
    lower,upper=inner[-1],inner[1]
    def inside(v):
        # The tongue and dark lining tile the same ruled surface. No z
        # overlay and no free-standing primitive can cross a lip.
        v=np.broadcast_to(v,x.shape)[:,None]
        p=lower*(1-v)+upper*v
        p[:,2]-=(.007*influence*np.sin(pi*v[:,0]))
        return p
    bottom=.055+.065*(1-influence)
    tongue=bottom+.256*np.sqrt(np.maximum(0,1-(x/.36)**2))*(1+.12*np.cos(14*x))
    band(5,[lower,inside(bottom)])
    band(22,[inside(bottom),inside(tongue)])
    band(21,[inside(tongue),inside(.60),inside(1-bottom)])
    band(5,[inside(1-bottom),upper])

def finish(name,t,ids,tr,q,scale):
    def smooth(a,b):
        x=max(0,min(1,(t-a)/(b-a)))
        return x*x*(3-2*x)
    def window(a,b,c,d):return smooth(a,b)*smooth(d,c)
    def rotate(a):return Rotation.from_euler('xyz',a,degrees=True)
    head=Rotation.from_quat(q[ids['Head']])
    origin=tr[ids['Head']]
    if name=='Shades':
        alpha=window(.035,.16,.86,.986)
        wear=window(.139,.361,.774,.931)
        adjust=window(.405,.45,.48,.537)
        i=ids['Shades']
        scale[i]=max(.0001,alpha)
        tr[i]=origin+head.apply([.25*(1-wear),.146-.823*(1-wear)+.047*adjust,.939+.361*(1-wear)])
        q[i]=(head*rotate([18*(1-wear),0,17*(1-wear)+3*adjust])).as_quat()
    if name=='Beg':
        # Lead with the upper lip, then drop the jaw. The second tap
        # opens it a little further and the paw retracts before closing.
        gape=window(.125,.309,.773,.938)
        beat=window(.355,.41,.43,.506)+window(.585,.645,.67,.746)
        tr[ids['UpperLip']]+=[0,.059*window(.098,.256,.821,.95),.005*gape]
        tr[ids['LowerLip']]+=[0,-.182*gape-.023*beat,-.035*gape]

# These are joints in the original paw, in its local space. The rest
# fingertip belongs to the inner toe of the three-lobed shape in paw_field.
KNUCKLE=np.array([-.121,-.022,.044])
FINGERTIP=np.array([-.173,-.033,.276])
FOLD=np.array([.07,-.022,.058])

def point_paw(t,local,ids,tr,angles,paw,window):
    lift=window(.086,.329,.73,.953)
    spread=window(.18,.337,.705,.856)
    tap=window(.355,.41,.43,.506)+window(.585,.645,.67,.746)
    # Open the knuckle on a fixed radius and flex the other toes under
    # the palm. Neither the paw nor a digit is scaled at any point.
    link=np.array([.084,-.128,.031])
    joint=ids['Point']
    turn=Rotation.from_rotvec(np.array([-.6,-.8,0])*spread*.78)
    tr[joint]+=turn.apply(link)-link
    angles[joint]=np.array([-9.,-34.,-7.])*spread
    angles[ids['Curl']]=np.array([30.,0.,-6.])*spread
    def rotate(a):return Rotation.from_euler('xyz',a,degrees=True)
    wrist=np.array([-51.+6*tap,-12.-3*tap,8.-5*tap])
    toe=tr[joint]+rotate(angles[joint]).apply(FINGERTIP-KNUCKLE)
    head=ids['Head']
    goal=tr[head]+rotate(angles[head]).apply([.154-.079*tap,-.393+.029*tap,1.023-.137*tap])
    reach=goal-rotate(wrist).apply(toe)
    # The elbow swings out as the paw comes up and eases back on release.
    arc=np.array([.14,-.039,.076])*4*lift*(1-lift)
    delta=lift*(reach-local[ids['PawR']])+arc
    paw('R',*delta,wrist[0]*lift,wrist[2]*lift)
    angles[ids['PawR'],1]=wrist[1]*lift
