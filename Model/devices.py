"""Miniature props in glTF coordinates. The computer lid pivots on a separate joint."""
from math import pi,sin,cos
import numpy as np

def build(patch,oval):
    def box(bone,mat,pos,half,bevel,emit):
        # Rounded box as four bevel rings and side walls.
        x,y,z=half
        d=min(bevel,x*.94,y*.94,z*.94)
        angles=np.r_[-1.569,-1.,-.5,0.,0.,.5,1.,1.569]
        out=[];normals=[]
        for i,a in enumerate(angles):
            row=[];ns=[]
            for quadrant,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
                for b in np.linspace(0,pi/2,6)+quadrant*pi/2:
                    n=np.array([cos(b)*cos(a),sin(b)*cos(a),sin(a)])
                    row.append(np.array(pos)+[sx*(x-d),sy*(y-d),(-1 if i<4 else 1)*(z-d)]+n*d)
                    ns.append(n)
            out.append(row);normals.append(ns)
        for end,s in [(0,-1),(-1,1)]:
            out.insert(0 if s<0 else len(out),[np.array(pos)+[0,0,s*z]]*24)
            normals.insert(0 if s<0 else len(normals),[[0,0,s]]*24)
        emit(bone,mat,np.array(out),np.array(normals))
    def rounded(bone,mat,pos,half,bevel):
        box(bone,mat,pos,half,bevel,patch)
    # Indigo case, pale rim, hinge and keys.
    rounded('Keys',15,(0,0,0),(.593,.041,.381),.032)
    rounded('Keys',16,(0,.043,.024),(.566,.013,.314),.012)
    for j in range(3):
        for i in range(10):
            rounded('Keys',15,((i-4.5)*.098,.069,.19-j*.108),(.043,.014,.042),.011)
    rounded('Keys',15,(0,.064,-.183),(.201,.014,.074),.012)
    rounded('Lid',15,(0,.377,0),(.592,.38,.035),.032)
    rounded('Lid',11,(0,.39,-.037),(.54,.316,.008),.007)
    for i in range(4):
        rounded('Lid',6,(-.15+.047*i,.56-.081*i,-.047),(.30-.044*i,.013,.004),.003)
    # Paw emblem on the outer shell.
    oval('Lid',6,(0,.348,.04),(.092,.063,.009))
    for i in [-1,0,1]:oval('Lid',6,(.085*i,.471-.024*abs(i),.04),(.034,.039,.009))
    rounded('Phone',15,(0,0,0),(.162,.312,.048),.041)
    rounded('Phone',11,(0,0,.027),(.15,.30,.033),.029)
    rounded('Phone',2,(0,0,-.044),(.137,.271,.013),.012)
    for x in [-.092,-.026]:
        oval('Phone',5,(x,.224,.060),(.03,.03,.013))
        oval('Phone',6,(x-.007,.232,.073),(.008,.008,.003))
    oval('Phone',6,(0,0,.06),(.043,.043,.006))
    rounded('Phone',12,(.16,.083,.005),(.009,.061,.026),.006)
    # Each cover rotates about the spine. A separate leaf crosses between them.
    for side,name in [(-1,'BookL'),(1,'BookR')]:
        rounded(name,17,(side*.317,0,0),(.323,.41,.032),.024)
        rounded(name,18,(side*.325,0,-.063),(.298,.39,.036),.019)
        rounded(name,12,(side*.065,0,.036),(.009,.384,.005),.004)
        for h in (-.33,.33):
            rounded(name,12,(side*.337,h,.034),(.257,.008,.006),.004)
        for h in range(6):
            rounded(name,15,(side*.325,.25-h*.086,-.106),(.235-.019*(h%3),.011,.005),.003)
    rounded('BookR',12,(.334,.04,.043),(.017,.159,.006),.004)
    for sign in (1,-1):
        for h in (-.05,.06,.17):
            oval('BookR',12,(.334+sign*.059,h,.05),(.058,.027,.008))
    rounded('BookL',8,(-.31,-.393,-.035),(.04,.128,.01),.007)
    rounded('Paper',18,(.318,0,0),(.31,.392,.009),.006)
    for i in range(6):
        rounded('Paper',15,(.32,.26-i*.083,-.01),(.213+.025*(i%2),.008,.003),.002)
    # Curved wraparound frames, smoked lenses and a pair of cool reflections.
    def lens(m,pos,half,radius,angle=0):
        def curved(name,mat,p,n):
            x,y,z=p.transpose(2,0,1)
            z-=.33*x*x
            if angle:
                x0=x-pos[0];y0=y-pos[1]
                x[:]=pos[0]+x0*cos(angle)-y0*sin(angle)
                y[:]=pos[1]+y0*cos(angle)+x0*sin(angle)
                z[:]=pos[2]-.33*x*x
            patch(name,mat,p,n)
        box('Shades',m,pos,half,radius,curved)
    lens(5,(0,.084,0),(.153,.042,.037),.03)
    for s in (-1,1):
        lens(5,(s*.392,0,0),(.365,.237,.063),.061)
        lens(19,(s*.392,0,.065),(.307,.184,.019),.018)
        lens(20,(s*.392-.103,.043,.088),(.023,.123,.004),.003,-.54)
        lens(20,(s*.392+.004,.055,.088),(.011,.103,.004),.003,-.54)
        lens(12,(s*.71,.126,.061),(.02,.02,.012),.011)
        rounded('Shades',5,(s*.734,.099,-.539),(.03,.03,.36),.026)
    # Rounded extended digit, posed toward the open mouth in world space.
    oval('Point',1,(0,0,.145),(.077,.077,.217))
