"""Secondary animation. Attach glasses and the extended toe after the IK pass."""
from math import sin,pi
from scipy.spatial.transform import Rotation
import numpy as np

def add_face(joint):
    for name in ('LipOpen','MouthInset'):
        joint(name,(0,.674,1.245),'Head')

def inside(patch):
    def surface(material,xr,yr,center,extra):
        a=np.arange(64)*2*pi/64
        b=np.linspace(-1.57,1.57,24)[:,None]
        x=xr*np.cos(b)*np.cos(a)
        y=yr*np.sin(b)+0*x
        z=np.cos(b)*np.sin(a)
        p=np.stack((x,.674+center+y+.171*x*x,1.332-.34*x*x+.016*z+extra),2)
        n=np.stack((x/xr,y/yr,z),2)
        patch('MouthInset',material,p[:,::-1],n[:,::-1])
    surface(21,.576,.137,0,0)
    surface(22,.30,.053,-.081,.022)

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
    gape=window(.13,.31,.79,.925) if name=='Beg' else 0
    scale[ids['LipOpen'],1]=1+gape*.79
    i=ids['MouthInset']
    tr[i,2]-=.28*(1-gape)
    scale[i]=[.62+.38*gape,.001+gape,.97]
    if name=='Beg':
        digit=ids['Point']
        point=window(.175,.336,.75,.89)
        finger=tr[ids['PawR']]+np.array([-.092,.068,.086])
        end=origin+head.apply([.051+.069*sin(6*pi*t),-.293,.951])
        direction=end-finger
        z=direction/np.linalg.norm(direction)
        x=np.cross([0,1,0],z)
        x/=np.linalg.norm(x)
        q[digit]=Rotation.from_matrix(np.column_stack([x,np.cross(z,x),z])).as_quat()
        tr[digit]=finger
        scale[digit]=max(.0001,point)*np.array([1.,1.,min(1.54,np.linalg.norm(direction)/.36)])
