"""Curved lips and a skinned oral cavity, plus secondary motion after IK."""
from math import sin,pi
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
        digit=ids['Point']
        point=window(.175,.338,.75,.875)
        finger=tr[ids['PawR']]+np.array([-.092,.068,.086])
        end=origin+head.apply([-.025-.071*beat,-.364-.011*beat,.941-.072*beat])
        direction=end-finger
        z=direction/np.linalg.norm(direction)
        x=np.cross([0,1,0],z)
        x/=np.linalg.norm(x)
        q[digit]=Rotation.from_matrix(np.column_stack([x,np.cross(z,x),z])).as_quat()
        tr[digit]=finger
        scale[digit]=max(.0001,point)*np.array([1.,1.,min(1.88,np.linalg.norm(direction)/.36)])
