"""Pose library in right-handed glTF coordinates. Durations are 25 Hz intervals."""
from math import pi,sin,cos,tanh
import numpy as np

# The same order and timings are used for the Unity and desktop catalogs.
catalog = [
 ('Idle',100,'Оглядываться'),('Walk',56,'Прогуляться'),('Sit',75,'Сесть'),
 ('Wave',50,'Помахать лапой'),('Sleep',125,'Спать'),('Stretch',75,'Потянуться'),
 ('Jump',30,'Прыгнуть'),('Pet',50,'Погладить'),('Held',40,'Повиснуть на весу'),
 ('Lift',12,'Поднять за шкирку'),('Squirm',32,'Побарахтаться'),('Fall',14,'Падение'),
 ('Land',16,'Приземлиться'),('Run',32,'Пробежаться'),('Sneak',80,'Подкрасться'),
 ('Pounce',42,'Охотничий прыжок'),('Ball',84,'Поиграть с мячом'),
 ('Butterfly',92,'Поймать бабочку'),('Mouse',74,'Игрушечная мышь'),
 ('ChaseTail',70,'Погоняться за хвостом'),('Roll',59,'Перекатиться'),
 ('Beg',65,'Попросить угощение'),('Knead',72,'Помять лапками'),
 ('Wash',80,'Умыться'),('Scratch',55,'Почесать ухо'),('Shake',37,'Отряхнуться'),
 ('Sneeze',40,'Чихнуть'),('Startle',40,'Вздрогнуть'),('Sniff',62,'Принюхаться'),
 ('Dance',84,'Станцевать'),('Typing',126,'Печатать на ноутбуке'),('Call',116,'Позвонить по телефону'),
 ('Reach',24,'Зацепиться лапами'),('Climb',32,'Карабкаться'),('Mount',30,'Подтянуться'),
 ('IdleListen',100,'Прислушаться'),('IdleDoze',100,'Задремать'),
 ('IdleTail',100,'Обернуться за хвостом'),('IdlePaws',100,'Потоптаться лапкой'),('Read',145,'Читать книгу'),('Shades',107,'Надеть солнцезащитные очки')]
props=('BallToy','WingL','WingR','Bug','ToyMouse','Keys','Lid','Phone','BookL','BookR','Paper','Shades','Point')

def toys(patch):
    # Mesh props rotate on their own pivots. They retract inside the torso outside a game.
    def oval(j,m,p,r):
        lat=np.linspace(-1.57,1.57,15)[:,None]
        lon=np.arange(24)*2*pi/24
        n=np.stack([np.cos(lat)*np.cos(lon),np.sin(lat)*np.ones_like(lon),np.cos(lat)*np.sin(lon)],axis=-1)
        patch(j,m,(p+n*r)[:,::-1],n[:,::-1])
    from devices import build
    build(patch,oval)
    oval('BallToy',11,[0,0,0],[.197]*3)
    for i in range(3):
        b=i*2*pi/3
        oval('BallToy',6,[.197*sin(b),.197*cos(b),0],[.045]*3)
        oval('BallToy',6,[0,.197*sin(b),.197*cos(b)],[.041]*3)
    for side,k in [(-1,'L'),(1,'R')]:
        oval('Wing'+k,12,[side*.118,.065,0],[.122,.128,.024])
        oval('Wing'+k,8,[side*.09,-.064,0],[.084,.081,.023])
        oval('Wing'+k,6,[side*.138,.093,.021],[.031,.03,.009])
        oval('ToyMouse',7,[side*.091,.112,.045],[.065,.068,.035])
        oval('ToyMouse',2,[side*.08,.031,.103],[.025]*3)
    oval('Bug',5,[0,0,0],[.024,.122,.036])
    oval('ToyMouse',13,[0,0,0],[.132,.114,.202])
    oval('ToyMouse',7,[0,0,.204],[.034]*3)
    for i in range(11):
        u=i/10
        oval('ToyMouse',7,[.051*sin(5*u),.051*cos(5*u),-.183-.022*i],[.016]*3)

def perform(name,t,local,indices,tr,rot,sc):
    def ease(l,r):
        u=max(0,min(1,(t-l)/(r-l)))
        return u*u*(3-2*u)
    def peak(l,m,r):return ease(l,m)*ease(r,m)
    def window(l,m,r,h):return ease(l,m)*ease(h,r)
    a=2*pi*t
    # An additive layer over the relaxed pose, except for the continuous carry sequence.
    def add(bone,d=(0,0,0),e=(0,0,0),stretch=(0,0,0)):
        i=indices[bone];tr[i]+=d;rot[i]+=e;sc[i]+=stretch
    def setp(bone,d=(0,0,0),e=(0,0,0),scale=(1,1,1)):
        i=indices[bone];tr[i]=local[i]+d;rot[i]=e;sc[i]=scale
    def close(amount):
        for k in 'LR':
            b=min(1,max(0,amount))
            setp('Blink'+k,(0,.017*b,-.17*min(1,max(0,(b-.76)*7))),scale=(1,1-.98*b,1))
            setp('Shut'+k,(0,0,-.14*min(1,max(0,(.78-b)*5.5))))
    def ears(degrees):
        for s,k in [(-1,'L'),(1,'R')]:add('Ear'+k,e=(degrees*.4,0,-s*degrees))
    def paw(k,dx,dy,dz,bend,roll=0,pad=0):
        add('Paw'+k,(dx,dy,dz),(bend,0,roll))
        add('Shoulder'+k,(dx*.36,dy*.38,dz*.32),(bend*.34,0,roll*.3))
        if pad:add('Pads'+k,(0,-.077*pad,0))
    def toy(k,xyz,rotation):
        amount=max(.0001,window(0,.085,.91,1))
        setp(k,xyz,rotation,(amount,)*3)
    def wag(phase,amp):
        for j in range(5):add('Tail'+str(j),e=(0,0,amp*sin(phase-.48*j)))
    for k in props:setp(k,scale=(.0001,)*3)
    f=window(0,.19,.8,1)
    if name in ('Lift','Held','Squirm','Fall','Land'):
        # Let shoulders rise first. Feet hang below the shoulders, while the hindquarters
        # and tail lag behind. Held and Squirm start and finish in the same pose.
        lift=ease(0,.82) if name=='Lift' else 1
        release=ease(0,1) if name=='Fall' else float(name=='Land')
        hang=lift*(1-release)
        sway=sin(a) if name in ('Held','Squirm') else 0
        kick=f if name=='Squirm' else 0
        landing=1-ease(0,.25) if name=='Land' else 1
        jump=lift*release*landing
        compress=peak(.07,.30,.72) if name=='Land' else 0
        recover=peak(.34,.60,1) if name=='Land' else 0
        lean=peak(0,.42,1) if name=='Lift' else 0
        sh=.78*hang+.20*jump-.106*compress+.043*recover
        setp('Root',(0,0,-.11*hang),(0,35*hang,4*sway+8*kick*sin(2*a)))
        setp('Chest',(.062*sway,sh,-.047*hang),(-29*hang,0,3*sway),(1-.08*hang,1+.135*hang-.11*compress,1-.14*hang))
        setp('Hip',(.112*sway,.247*hang+.22*jump-.044*compress,.264*hang),(-22*hang,0,6*sway))
        setp('Head',(-.045*sway,.827*hang+.143*lean+.167*jump-.165*compress+.052*recover,-.194*hang),
             (-4+13*hang+3*lean+6*compress,9-8*hang-10*kick*sin(2*a),-6*sway))
        for s,k in [(-1,'L'),(1,'R')]:
            setp('Ear'+k,e=(14*hang,0,-s*(23*hang+16*jump+9*compress)))
            phase=3*a+s*1.4
            dy=.27*hang+.081*s*sway+.136*kick*sin(phase)+.137*jump
            setp('Shoulder'+k,(s*.06*hang,.50*hang+.094*jump,-.032*hang),(22*hang,0,0))
            setp('Paw'+k,(s*(.051*hang+.168*jump+.11*kick),dy,-.238*hang+.08*s*sway+.097*kick*cos(phase)+.135*jump),
                 (48*hang+18*kick*sin(phase)-13*jump,0,s*7*hang))
            setp('Hock'+k,(.11*sway+s*.088*jump,.045*hang+.099*jump+.09*kick*(1+cos(phase)),.193*hang+.105*kick*sin(phase)-.121*jump),(21*hang,0,0))
        for j in range(5):
            setp('Tail'+str(j),e=((-21 if j==0 else -7)*hang-2,0,(-15,-7,1,6,9)[j]+6*sway+kick*8*sin(3*a-.45*j)))
        close(max(compress,.97*lean,kick*peak(.21,.36,.52)))
    elif name=='Pounce':
        wind=peak(0,.24,.47);leap=peak(.31,.505,.695);hit=peak(.56,.72,1)
        add('Root',(0,.32*leap,.173*leap-.19*wind))
        add('Hip',(.091*wind*sin(5*a),.141*wind,0))
        add('Head',(0,-.13*wind-.155*hit,.052*hit),(7*wind+6*hit,0,0))
        for i,k in enumerate('LR'):
            paw(k,(-1+2*i)*.083*leap,.16*leap,.238*leap+.107*hit,-20*leap)
            add('Hock'+k,(0,.06*leap,-.207*leap))
        ears(wind*25);close(hit);wag(4*a,8*wind)
    elif name in ('Ball','Mouse','Butterfly'):
        if name=='Ball':
            # Two alternating taps, a rebound, then the last paw traps the ball.
            x=-.04+.74*cos(3*a)
            toy('BallToy',(x,.215+.21*abs(sin(3*a)),1.37),(0,0,-x*290))
            add('Head',(.089*x*f,.067*f,0),(9*f,26*x*f,0))
            for i,k in enumerate('LR'):
                tap=max(0,(-1+2*i)*cos(3*a+.45))*f
                paw(k,-.074*tap,.262*tap,.239*tap,-34*tap,0,tap)
        elif name=='Mouse':
            x=.24+.84*sin(2*a)
            catch=peak(.63,.79,.93)
            toy('ToyMouse',(x,.14+.036*abs(sin(6*a)),1.435+.074*cos(4*a)),(0,80*tanh(6*cos(2*a)),0))
            add('Head',(.136*x*f,-.118*catch,.082*f),(7*f,29*x*f,-4*x*f))
            add('Hip',(0,.152*f,0))
            paw('L',-.23*catch,.17*f*(1-catch),.23*catch,-23*f)
            wag(3*a,7*f)
        else:
            x=.26+.94*sin(a+.17);y=1.79+.43*sin(2*a)
            for i,k in enumerate(('Bug','WingL','WingR')):
                toy(k,(x,y,1.35),(0,36+(0,-1,1)[i]*66*sin(13*a),14*sin(2*a)))
            add('Head',(0,.182*f,-.05*f),(-18*f,26*x*f,6*x*f))
            for i,k in enumerate('LR'):
                swat=peak(.53,.70,.87) if i==0 else peak(.1,.21,.38)
                paw(k,.11*(-1+2*i)*swat,.74*swat,.145*swat,-77*swat,26*sin(a)*swat,swat)
        ears(-6*f)
    elif name=='ChaseTail':
        u=ease(.09,.9)
        add('Root',(0,.043*f*abs(sin(5*a)),0),(0,-720*u,0))
        add('Head',(-.17*f,.083*f,-.014*f),(0,-48*f,9*f))
        add('Hip',(.103*f,.114*f,0))
        for i,k in enumerate('LR'):
            paw(k,0,.133*f*max(0,sin(5*a+i*pi)),.09*f*cos(5*a+i*pi),0)
        wag(2*a,6*f)
    elif name=='Roll':
        u=ease(.085,.895)
        angle=2*pi*u
        # Roll around the longitudinal axis, keeping the body's lower outline near the ground.
        add('Root',(.86*sin(angle)-.2*f,.93*(1-cos(angle))+.13*f,0),(0,0,360*u))
        add('Head',(0,-.17*f,-.13*f),(9*f,0,0))
        for s,k in [(-1,'L'),(1,'R')]:
            paw(k,-s*.13*f,.207*f,-.14*f,-36*f,s*23*f,f)
        ears(36*f);close(f)
    elif name=='Dance':
        dance=name=='Dance'
        bounce=sin(4*a) if dance else sin(2*a)*.4
        add('Root',(0,.111*f*max(0,bounce) if dance else 0,0),(0,20*f,0))
        add('Chest',(0,.358*f,-.151*f),(-21*f,0,0))
        add('Head',(.167*f*bounce,.45*f,-.256*f),(-12*f,-14*f*bounce,14*f*bounce))
        for s,k in [(-1,'L'),(1,'R')]:
            paw(k,s*f*(.18 if dance else -.195),f*(.565+s*.219*bounce),-.013*f,-61*f,s*(24+17*bounce)*f,f)
        close(f*max(0,bounce));wag(3*a,8*f)
    elif name=='Knead':
        add('Chest',(0,.088*f,0));add('Head',(0,.073*f,0),(6*f,0,6*f*sin(3*a)))
        for s,k in [(-1,'L'),(1,'R')]:
            press=(1+s*sin(3*a))*.5*f
            paw(k,0,.168*press,.11*(f-press),-21*press)
        close(.97*f)
    elif name=='Wash':
        swipe=f*(.5+.5*sin(3*a))
        add('Head',(.088*f,.11*f,0),(8*f,-13*f,6*swipe))
        paw('R',.161*f,.536*f+.425*swipe,.282*f,-62*f,-13*swipe,f)
        close(f);ears(11*swipe)
    elif name=='Scratch':
        beat=f*sin(7*a)
        add('Head',(.084*f,.027*f,-.14*f),(0,18*f,-22*f+3*beat))
        add('Hip',(0,.077*f,.033*f))
        add('HockR',(.394*f,.74*f+.131*beat,.424*f),(-57*f,0,31*f))
        add('EarR',e=(0,0,-31*f+8*beat));close(f)
    elif name=='Shake':
        add('Head',(.08*f*sin(5*a),.096*f,0),(0,33*f*sin(5*a),14*f*cos(5*a)))
        add('Chest',(.067*f*sin(5*a-.8),.104*f,0),(0,0,9*f*sin(5*a-.8)))
        ears(16*f*(1+cos(5*a)));close(f);wag(5*a,8*f)
    elif name=='Sneeze':
        inhale=peak(.03,.384,.53);snap=peak(.43,.56,.76);bob=peak(.59,.741,.97)
        add('Head',(0,.218*inhale-.165*snap+.07*bob,.118*snap),(-24*inhale+26*snap-7*bob,0,3*inhale))
        add('Chest',(0,.102*inhale-.044*snap,0));ears(27*snap);close(max(snap,peak(.38,.51,.72)))
    elif name=='Startle':
        jump=peak(.05,.218,.443)
        add('Root',(0,.284*jump,-.214*f))
        add('Head',(0,.251*f,-.069*f),(-10*f,-27*f,8*f))
        add('Hip',(0,.125*f,0))
        for s,k in [(-1,'L'),(1,'R')]:paw(k,.09*s*f,.15*jump,-.151*f,14*jump)
        ears(37*f);wag(6*a,5*f)
    elif name=='Sniff':
        add('Head',(.186*f*sin(a),-.1*f+.029*f*sin(7*a),.101*f),(12*f+2*f*sin(7*a),25*f*sin(a),0))
        add('EarL',e=(0,0,17*peak(.2,.285,.34)));add('EarR',e=(0,0,-15*peak(.62,.68,.78)))
    elif name=='Typing':
        appear=window(.035,.162,.86,.99)
        open_lid=window(.14,.286,.764,.875)
        writing=window(.236,.321,.711,.81)
        look=window(.415,.46,.5,.565)
        yaw=12
        size=(max(.0001,appear),)*3
        setp('Keys',(.035,.095,1.264),(0,yaw,0),size)
        setp('Lid',(.035+.342*appear*sin(yaw*pi/180),.095+.054*appear,1.264+.342*appear*cos(yaw*pi/180)),
             (-87+103*open_lid,yaw,0),size)
        add('Chest',(0,.162*f,-.077*f))
        add('Head',(.04*sin(a*2)*f,.249*f+.023*writing*sin(a*7),-.16*f),
              (f*(13-17*look)+2*writing*sin(7*a),f*(2+8*sin(a*2)),3*f*sin(3*a)))
        for s,k in [(-1,'L'),(1,'R')]:
            reach=window(.015,.132,.875,.998)
            tap=(.5+.5*sin(11*a+s*1.52))*writing
            paw(k,-s*.184*reach+.036*sin(4*a)*writing,.19*reach+.094*tap+.165*(reach-writing),
                .138*reach+.046*writing*cos(6*a),-5*reach+13*tap,0)
        wag(2*a,3.5*f);close(peak(.63,.65,.673))
    elif name=='Call':
        reach=window(.03,.262,.775,.98)
        appear=window(.055,.14,.855,.96)
        talk=window(.28,.36,.708,.79)
        nod=sin(4*a)*talk
        size=(max(.0001,appear),)*3
        add('Chest',(0,.152*f,-.059*f))
        add('Head',(.047*reach,.196*f+.022*nod,-.144*f),
               (5*nod,-13*reach,-11*reach+2*nod))
        paw('R',.491*reach,.191*appear+.606*reach+.024*nod,-.332*reach+.095*appear,
            -60*reach,-21*reach,0)
        setp('Phone',(.61+.345*reach,.35+1.017*reach+.023*nod,1.21-.604*reach),
             (12*reach,36+24*reach,-24+8*reach),size)
        paw('L',-.098*talk,.176*talk*(1+sin(a*3)),.02*talk,-18*talk)
        wag(a,5*f);close(max(peak(.374,.43,.47),peak(.696,.719,.745)))
    elif name=='Read':
        size=max(.0001,window(.025,.139,.865,.995))
        opened=window(.11,.24,.753,.9)
        flip=window(.34,.352,.50,.52)+window(.59,.607,.731,.75)
        turn=ease(.35,.51)+ease(.59,.75)
        reading=window(.194,.31,.76,.9)
        for s,k in [(-1,'BookL'),(1,'BookR')]:
            setp(k,(.09,.491,1.463),(-16,s*(81-54*opened)+13,0),(size,)*3)
        page=(turn%1)
        setp('Paper',(.09,.49+.145*sin(pi*page),1.428),(-17,42+121*page,0),(max(.0001,flip),)*3)
        add('Chest',(0,.201*f,-.04*f))
        add('Head',(.022*sin(5*a)*reading,.238*f+.027*cos(a*4)*reading,-.123*f),
             (13*f+2*sin(5*a)*reading,3*f+11*sin(3*a)*reading,3*sin(2*a)*reading))
        for s,k in [(-1,'L'),(1,'R')]:
            lift=sin(pi*page) if s==1 else 0
            paw(k,-s*.026*f-.18*lift,.242*f+.288*lift,.072*f+.104*lift,-36*f-16*lift,-13*s*f)
        close(max(peak(.266,.293,.33),peak(.72,.755,.796)))
    elif name=='Shades':
        wear=window(.139,.361,.774,.931)
        gesture=window(.033,.15,.48,.62)+window(.686,.765,.891,.99)
        adjust=window(.405,.45,.48,.537)
        add('Chest',(0,.089*f,0))
        add('Head',(0,.065*f,-.07*f),(-10*wear+9*adjust,13*wear,-7*wear))
        paw('R',gesture*.34,gesture*(.23+.695*wear+.073*adjust),gesture*(.28-.52*wear),-61*gesture,-12*gesture)
        wag(1.5*a,4*f)
    elif name=='Beg':
        asking=window(.04,.26,.8,.99)
        point=window(.16,.355,.727,.912)
        tap=sin(6*pi*t)*point
        add('Chest',(0,.24*asking,-.057*asking),(-7*asking,0,0))
        add('Head',(-.027*asking,.178*asking,-.14*asking),(-9*asking+2*tap,20*asking,-4*asking))
        paw('R',.522*point+.044*tap,.23*asking+.4*point+.049*tap,.213*point,-34*point,-31*point)
        paw('L',-.042*asking,.09*asking*(1+.63*sin(4*a)),0,-11*asking)
        ears(8*asking);wag(2*a,6*asking)
