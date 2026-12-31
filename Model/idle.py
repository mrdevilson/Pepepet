"""Quiet four-second vignettes. All start and finish at the base idle pose."""
from math import sin,cos,pi
import numpy as np

names=('IdleListen','IdleDoze','IdleTail','IdlePaws')

def animate(name,t,ids,tr,rot,scale):
    a=2*pi*t
    def smooth(a,b):
        x=max(0,min(1,(t-a)/(b-a)))
        return x*x*(3-2*x)
    def span(a,b,c,d):return smooth(a,b)*smooth(d,c)
    def tap(a,b,c):return span(a,b,b,c)
    def shift(key,p=(0,0,0),ang=(0,0,0)):
        tr[ids[key]]+=p;rot[ids[key]]+=ang
    def blink(amount):
        for k in 'LR':
            tr[ids['Blink'+k],1]+=.017*amount
            tr[ids['Blink'+k],2]-=.175*min(1,max(0,(amount-.76)/.15))
            scale[ids['Blink'+k],1]=1-.98*amount
            tr[ids['Shut'+k],2]+=.14*min(1,max(0,(amount-.59)/.19))
    if name=='IdleListen':
        lift=span(.10,.29,.60,.87); tilt=span(.29,.45,.65,.82)
        shift('Head',(.051*tilt,.118*lift,-.036*lift),(-11*lift,18*lift,-13*tilt))
        shift('Chest',(0,.047*lift,0))
        shift('EarR',ang=(-14*lift,24*lift,-21*tap(.04,.1,.19)))
        shift('EarL',ang=(6*lift,-12*lift,21*tap(.18,.24,.34)))
        blink(tap(.77,.813,.86))
    elif name=='IdleDoze':
        drift=span(.04,.53,.68,.82)
        wake=tap(.698,.812,.944)
        shift('Chest',(0,-.054*drift+.026*wake,0))
        shift('Head',(-.071*drift,-.206*drift+.084*wake,.053*drift),(8*drift-9*wake,0,8*drift))
        shift('EarL',ang=(0,0,16*drift-9*wake))
        shift('EarR',ang=(0,0,-12*drift))
        blink(max(span(.21,.42,.691,.745),tap(.82,.853,.899)))
    elif name=='IdleTail':
        check=span(.22,.415,.642,.909)
        shift('Head',(.041*check,.049*check,-.06*check),(4*check,44*check,-6*check))
        shift('EarR',ang=(0,24*check,-21*check))
        for j in range(5):
            q=.036*j
            sweep=span(.025+q,.31+q,.49+q,.81+q)
            shift('Tail'+str(j),ang=(10*sweep,4*sweep,(-6 if j<2 else -17)*sweep+4*sin(2*a-.5*j)*sweep))
        blink(tap(.63,.682,.73))
    elif name=='IdlePaws':
        weight=span(.06,.24,.68,.90)
        first=tap(.18,.315,.44)
        second=tap(.44,.535,.665)
        lift=first+.66*second
        shift('Chest',(-.054*weight,.043*weight,0),(0,0,3*weight))
        shift('Head',(.053*weight,.026*weight,.054*weight),(12*weight,11*weight,-8*lift))
        shift('PawR',(.038*lift,.112*lift,.106*lift),(-16*lift,0,0))
        shift('ShoulderR',(0,.047*lift,.051*lift))
        shift('PawL',(0,.044*tap(.69,.74,.84),0))
        blink(tap(.425,.47,.51))
