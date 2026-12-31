"""Entry, stance-aware exit and turning samples for the desktop sprite renderer."""
from math import pi, sin
import struct
import numpy as np
from anatomy import smooth,GAITS,STOPS,RAMPS,TURN_FRAMES

def export(output,pose,solve,ids):
    rest=pose('Idle',0,raw=True)
    def ramp(name,i,n,slot):
        entering=slot is None
        elapsed=i/n
        u=elapsed if entering else 1-elapsed
        distance=n*(u**3-.5*u**4)
        # Integrate smoothstep speed. End exactly at the seam; exits continue
        # from a chosen support phase rather than unwinding the start pose.
        phase=((distance-n*.5)/GAITS[name][0] if entering else
               slot/STOPS+(n*.5-distance)/GAITS[name][0])%1
        raw=pose(name,phase,raw=True)
        blend=smooth(0,1,u)
        b=np.full((len(ids),1),blend)
        for bone in ('Head','EarL','EarR'):
            b[ids[bone]]=smooth(0,.84,u) if entering else smooth(.16,1,u)
        for j in range(5):
            b[ids['Tail'+str(j)]]=smooth(.08+.047*j,1,u) if entering else smooth(0,.89-.04*j,u)
        tr,rot,scale=[r+(q-r)*b for r,q in zip(rest,raw)]
        # Load the hips before moving and dip the shoulders as weight settles.
        delay=sin(pi*elapsed)**2
        if entering:
            tr[ids['Hip'],1]-=.042*delay
            rot[ids['Head'],0]-=5*delay
        else:
            tr[ids['Chest'],1]-=.062*delay
            tr[ids['Head'],1]-=.105*delay
            rot[ids['Head'],0]+=8*delay
            tr[ids['Head'],2]+=.053*delay
        for k,sign in [('L',1),('R',-1)]:
            tr[ids['Paw'+k],1]+=.084*delay*(1+sign*sin(2*pi*elapsed))
            tr[ids['Hock'+k],1]+=.047*delay*(1-sign*sin(2*pi*elapsed))
        rot[ids['Root'],1]=-23*blend
        return np.hstack(solve(name,phase,tr,rot,scale))

    def pivot(u):
        tr,rot,scale=[v.copy() for v in rest]
        progress=smooth(0,1,u)
        rot[ids['Root'],1]=44*progress
        rot[ids['Head'],1]=9*(1-progress)+10*sin(pi*u)**2
        tr[ids['Chest'],1]+=.15*progress
        tr[ids['Head'],1]+=.165*progress
        for k,s in [('R',1),('L',-1)]:
            tr[ids['Paw'+k],1]+=.135*sin(pi*u)**2*(1+s*sin(pi*2*u))
            tr[ids['Paw'+k],2]-=.23*progress
        for j in range(5):
            rot[ids['Tail'+str(j)]]*=1-progress
        return np.hstack(solve('Turn',u,tr,rot,scale))

    def write(f,prefix,frames):
        f.write(struct.pack('<i',len(prefix))+prefix.encode('ascii'))
        f.write(struct.pack('<i',len(frames)))
        f.write(np.array(frames,dtype='<f4').tobytes())
    with output.open('wb') as f:
        f.write(struct.pack('<ii',len(ids),1+len(GAITS)*(STOPS+1)))
        write(f,'Pivot',[pivot(i/(TURN_FRAMES//2)) for i in range(TURN_FRAMES//2+1)])
        for name,(intro,outro) in RAMPS.items():
            write(f,name+'In',[ramp(name,i,intro,None) for i in range(intro)])
            for slot in range(STOPS):
                write(f,name+'Stop'+str(slot)+'_',[ramp(name,i,outro,slot) for i in range(outro)])
