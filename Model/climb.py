"""Climbing in +Z. The two ends of the loop share the reach and mantle poses."""
from math import sin,cos,pi
import numpy as np

def claws(patch,rest,ids):
    # A tiny hooked ivory tip on each toe. Each set retracts into the foot,
    # inheriting its bend and rotation even during a change of grip.
    for k in ('L','R'):
        for bone,wide in [('Hook',1.),('Spur',.89)]:
            key=bone+k
            t=np.linspace(0,1,13)[:,None]
            a=np.arange(12)*pi/6
            n=np.stack([np.cos(a)+0*t,np.sin(a)*np.cos(t*.99),np.sin(a)*np.sin(t*.99)],axis=2)
            for j in (-1,0,1):
                arc=np.stack([j*(.169+.014*t),.016+.022*t-.078*t*t,
                              .184*t-.042*abs(j)-.04],axis=2)
                r=(.025*(1-t)**.68+.0005)*np.minimum(1,t*17+.01)
                patch(key,6,rest[ids[key]]+wide*(arc+r[:,:,None]*n),n)

def animate(action,t,ids,tr,rot,scale):
    def ease(a,b):
        v=max(0,min(1,(t-a)/(b-a)))
        return v*v*(3-2*v)
    reach=action=='Reach'
    mount=action=='Mount'
    phase=t if action=='Climb' else 0
    a=phase*2*pi
    up=ease(.10,.95) if reach else (ease(.85,.08) if mount else 1)
    rear=ease(.21,1) if reach else (ease(1,.29) if mount else 1)
    arms=ease(.04,.86) if reach else (ease(.82,.04) if mount else 1)
    vault=sin(pi*t)**2 if mount else 0
    load=ease(0,.19)*ease(.42,.19) if reach else 0
    press=cos(2*a-.3)
    def pose(bone,delta,angles,amount):
        i=ids[bone]
        tr[i]+=np.array(delta)*amount
        rot[i]+=np.array(angles)*amount
    def facing(bone,angles,amount):
        i=ids[bone]
        rot[i]+=amount*(np.array(angles)-rot[i])

    # The torso pitches as a continuous unit. Raise the pelvis with the pushing
    # leg instead of pinching it into the belly. The head leads the final pull.
    pose('Root',(-.047,0,.092),(0,-38,0),up)
    pose('Hip',(-.076*sin(a-.51),.373+.04*cos(2*a-.98),.56),(-60,0,6.1*sin(a-.36)),rear)
    pose('Chest',(.05*sin(a),.783+.035*press,.098),(-58,0,-4.1*sin(a)),up)
    pose('Head',(.031*sin(a),.685+.018*sin(2*a-.63),-.49),(-16+3*sin(2*a),7,4*sin(a)),up)
    pose('Head',(0,.133,.125),(-5,0,0),vault)
    pose('Head',(0,-.127,0),(11,0,0),load)
    pose('Chest',(0,-.072,0),(6,0,0),load)
    for side,k in [(-1,'L'),(1,'R')]:
        # While a paw carries weight its world height stays nearly constant.
        # The opposite pair flex and lift clear of the vertical face.
        def grip(v):
            v=v%1
            r=max(0,(v-.56)/.44)
            return .98*(.28-v+r-sin(2*pi*r)/(2*pi)),sin(pi*r)**2
        p=phase+(.5 if side==1 else 0)+.145
        hand,curl=grip(p)
        foot,push=grip(p+.46)
        pose('Shoulder'+k,(side*.045,.514+hand*.22,.284),(-24,0,0),arms)
        pose('Paw'+k,(side*.052,1.391+hand,.05-.124*curl),(-43+34*curl,0,side*6),arms)
        pose('Hock'+k,(side*.017,.335+foot,.986-.117*push),(-35+23*push,0,side*4),rear)
        pose('Hock'+k,(0,.086,.076),(-4,0,0),vault)
        pose('Ear'+k,(0,0,0),(7,0,-side*14),up)
        for name,grasp,flex in [('Hook',arms,curl),('Spur',rear,push)]:
            visible=min(1,max(0,(grasp-.32)/.48))*(1-.90*flex)
            scale[ids[name+k]]=[1,max(.001,visible),max(.001,visible)]
    # Unroll the tail down and back from the sacrum. Compensate for the
    # rotation of its parent, then delay the tip behind the pelvic swing.
    pose('Tail0',(0,.282,-.014),(0,0,0),rear)
    for j,pitch in enumerate((11,-37,13,26,24)):
        lag=a-.61*j
        facing('Tail'+str(j),(pitch+3.4*sin(lag),2*cos(lag),3.7*sin(lag-.3)),rear)
