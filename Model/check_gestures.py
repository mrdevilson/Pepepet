"""Regression checks on the skinned vertices stored in the exported GLB."""
import numpy as np
from scipy.spatial.transform import Rotation
from check_motion import model,blob,unpack,catalog

joints=[node['name'] for node in model['nodes']]
primitives={p['material']:p['attributes'] for p in model['meshes'][0]['primitives']}

def read(index):
    accessor=model['accessors'][index]
    view=model['bufferViews'][accessor['bufferView']]
    dtype={5123:'<u2',5126:'<f4'}[accessor['componentType']]
    return np.frombuffer(blob,dtype,offset=view['byteOffset'],count=view['byteLength']//np.dtype(dtype).itemsize).reshape(accessor['count'],-1)

def vertices(material,prefix):
    data=primitives[material]
    x,j,w=[read(data[k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0')]
    include=np.isin(j,[i for i,name in enumerate(joints) if name.startswith(prefix)])
    valid=np.any(include & (w>0),axis=1)
    return x[valid],j[valid],w[valid]

def clip(name):
    i=next(i for i,item in enumerate(catalog) if item['name']==name)
    return unpack(model['animations'][i],catalog[i]['frames']+1)

def rotate(r,p):
    # Contract the small rotation directly for each point.
    return np.einsum('ij,nj->ni',r.as_matrix(),p)

def check_book():
    tracks=clip('Read')
    pages=[]
    for letter in 'AB':
        prefix='Page'+letter
        p,j,w=(np.concatenate(items) for items in zip(*(vertices(m,prefix) for m in (18,15))))
        assert len(p) and np.allclose(w.sum(axis=1),1)
        # Avoid testing duplicate vertices along all the bevel triangles.
        _,idx=np.unique(p,axis=0,return_index=True)
        p,j,w=p[idx],j[idx],w[idx]
        parts=[]
        for bone in np.unique(j[w>0]):
            row,slot=np.where((j==bone)&(w>0))
            parts.append((joints[bone],row,w[row,slot,None]))
        pages.append((p,parts))
    count=len(tracks['BookSpine','scale'])
    # Test integer frames AND halfway through every glTF interval. In the
    # middle of a slerp, normalizing the sum gives the exact rotation.
    clearance=1
    flips=[[],[]]
    for half in range(2*count-1):
        def val(name,prop):
            samples=tracks[name,prop]
            return (samples[half//2]+samples[(half+1)//2])*.5
        def rot(name):return Rotation.from_quat(val(name,'rotation'))
        origin=val('BookSpine','translation')
        size=val('BookSpine','scale')[0]
        if size<.015:continue
        for part in ['BookL','BookR','PageA0','PageB0']:
            assert np.allclose(val(part,'translation'),origin)
            assert np.allclose(val(part,'scale'),size)
        for i,(rest,pieces) in enumerate(pages):
            skinned=np.zeros_like(rest)
            for name,row,weight in pieces:
                # All page joints have identity inverse bind matrices.
                moved=rotate(rot(name),rest[row])*val(name,'scale')+val(name,'translation')
                skinned[row]+=moved*weight
            rel=(skinned-origin)/size
            assert np.isfinite(rel).all()
            outer=rel[rest[:,0]>.105]  # inside this radius the binding encloses both sides
            for cover in ('BookL','BookR'):
                gap=-rotate(rot(cover).inv(),outer)[:,2].max()
                clearance=min(clearance,gap)
                assert gap>0,(cover,half/2,i,gap)
            tip=rotate(rot('BookSpine').inv(),rel[rest[:,0]>.592]).mean(axis=0)
            flips[i].append(tip[0])
    for x in flips:
        assert x[0]>0>x[-1] and np.count_nonzero(np.diff(np.signbit(x)))==1
    assert min(np.subtract(flips[1],flips[0]))>0,'Leaves crossed'
    print('Both leaves turned once inside the covers. Minimum clearance',round(clearance,6))

def check_smile():
    # The lining and tongue use a convex combination of the head and the
    # two lips. All motions are relative to the head, including the fingertip.
    tracks=clip('Beg')
    offsets=[]
    for key in ('UpperLip','LowerLip'):
        d=tracks[key,'translation']
        offsets.append(d-d[0])
    upper,lower=offsets
    assert upper[:,1].max()>.05 and lower[:,1].min()<-.19
    for material in (8,21,22):
        p,j,w=vertices(material,('UpperLip','LowerLip'))
        assert len(p) and np.allclose(w.sum(axis=1),1)
        weights=np.stack([(w*(j==joints.index(k))).sum(axis=1) for k in ('UpperLip','LowerLip')],axis=1)
        # No motion beyond the corners of the smile.
        assert np.all(abs(p[:,0])<=.651)
        if material==8:continue
        expected=np.maximum(1-(p[:,0]/.65)**2,0)**.85
        assert np.allclose(weights.sum(axis=1),expected,atol=2e-6)
        u=np.minimum(abs(p[:,0]),.596)/.648
        v=np.maximum(abs(p[:,0])-.596,0)
        center=.644+.116*u*u+.036*u**6+.549*v-1.6*v*v
        for a,b in zip(upper,lower):
            y=p[:,1]+weights[:,0]*a[1]+weights[:,1]*b[1]
            assert np.all(y<=center+.0096+expected*a[1])
            assert np.all(y>=center-.0096+expected*b[1])
    # The pointing toe must be skinned into the paw. Test its actual tip
    # in the exported mesh, including intermediate motion of the wrist.
    import gestures
    for bone in ('Point','Curl'):
        assert joints.index(bone) in model['nodes'][joints.index('PawR')]['children']
        assert np.allclose(tracks[bone,'scale'],1)
    v,j,w=vertices(9,('Point',))
    influence=(w*(j==joints.index('Point'))).sum(axis=1)
    assert np.any((influence>0) & (influence<1))
    rest=v[influence>.999]-np.array([.43,.16,.996])
    tip=rest[np.linalg.norm(rest-gestures.FINGERTIP,axis=1).argmin()]
    assert np.linalg.norm(tip-gestures.FINGERTIP)<.017
    def apply(j,p):
        return Rotation.from_quat(tracks[j,'rotation']).apply(p)+tracks[j,'translation']
    toe=apply('Point',tip-gestures.KNUCKLE)
    length=np.linalg.norm(toe-tracks['Point','translation'],axis=1)
    assert np.ptp(length)<1e-6
    finger=apply('PawR',toe)
    assert np.max(np.linalg.norm(np.diff(finger,axis=0),axis=1))<.18
    local=Rotation.from_quat(tracks['Head','rotation']).inv().apply(finger-tracks['Head','translation'])
    active=local[22:46]
    assert abs(active[:,0]).max()<.18
    assert active[:,1].min()>-.44 and active[:,1].max()<-.31
    assert np.count_nonzero(np.diff((active[:,2]<.91).astype(int))==1)==2
    print('Lip contour, skinned toes, fixed fingertip length and both taps OK.')

if __name__=='__main__':
    check_book()
    check_smile()
