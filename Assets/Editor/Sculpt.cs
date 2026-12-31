using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using static UnityEngine.Mathf;

public partial class Kitten
{
    // Smooth union. Returns the influence of the second shape for skinning.
    static float Join(float a,float b,float k,out float w)
    {
        w=Clamp01(.5f+.5f*(a-b)/k);
        return Lerp(a,b,w)-k*w*(1-w);
    }
    static float Ellipse(Vector3 p,float x,float y,float z)
        => (Sqrt(p.x*p.x/(x*x)+p.y*p.y/(y*y)+p.z*p.z/(z*z))-1)*Min(x,y,z);

    // Head in local space. A tapered shell with a shallow scooped-out concha.
    static float Skull(Vector3 p,out float ear,out float pink)
    {
        float h=p.y/.695f;
        float x=Abs(p.x)/(.857f*(1-.123f*h)), z=p.z/.686f;
        float skull=(Pow(Pow(x*x+z*z,1/.88f)+Pow(Abs(h),2/.88f),.44f)-1)*.71f;
        ear=pink=0;
        if(p.y<.04f || Abs(p.x)<.115f || Abs(p.z)>.52f)return skull;
        float y=p.y-.25f;
        float u=Abs(p.x)-.44f-.329f*y;
        float depth=p.z-.046f+.19f*u;
        float t=Clamp01(y/.79f);
        float width=.43f*Pow(1-t,.725f);
        // Round off at the tangent of the tapered outer profile.
        float radial=u*u+depth*depth*2.36f;
        float shell=.75f*(y<.707f ? Sqrt(radial)-width
            : Sqrt(radial+(y-.645f)*(y-.645f))-.104f);
        shell=-Join(-shell,y+.035f,.234f,out _);
        float inner=Max(0,width-.083f);
        float hollow=Sqrt(u*u+Pow((depth+width*.56f+.042f)*1.22f,2)+Pow(Max(.263f-y,0)*1.54f,2))-inner;
        shell=-Join(-shell,hollow,.054f,out var hollowMix);
        float field=Join(skull,shell,.125f,out ear);
        pink=ear*hollowMix*Ease(.185f,.331f,y);
        return field;
    }
    static float Paw(Vector3 p)
    {
        float pad=Ellipse(p,.167f,.129f,.177f);
        for(int k=-1;k<=1;k++){
            var toe=p-V(.095f*k,-.028f,-.136f+.025f*Abs(k));
            pad=Join(pad,Ellipse(toe,.079f,.094f,.106f),.026f,out _);
        }
        return pad;
    }
    static float Trunk(Vector3 p,out float leg)
    {
        var q=p-V(0,.884f,.049f);
        q=Quaternion.Euler(-6.854f,0,0)*q;
        float x=q.x/.52f,z=q.z/.882f;
        float torso=(Pow(Pow(x*x+z*z,1/.91f)+Pow(Abs(q.y/.534f),2/.91f),.455f)-1)*.52f;
        leg=0;
        if(p.y>1.27f)return torso;
        bool fore=p.z<0;
        p.x=Abs(p.x);
        float lift=fore?.80f:.73f;
        float end=fore?-.468f:.461f;
        float h=Clamp01((p.y-.21f)/(lift-.21f));
        float axis=Lerp(end+.018f,fore?-.351f:.429f,h)+(fore?.041f:-.047f)*Sin(PI*h);
        var d=V(p.x-.267f-.034f*h,p.y-Clamp(p.y,.195f,lift),p.z-axis);
        float radius=.137f+(fore?.069f:.102f)*SmoothStep(0,1,h);
        float limb=V(d.x,d.y,d.z/(1+(fore?.085f:.23f)*h)).magnitude-radius;
        if(!fore){
            limb=Join(limb,Ellipse(p-V(.311f,.685f,.474f),.232f,.338f,.284f),.056f,out _);
        }
        if(p.y<.41f)limb=Join(limb,Paw(p-V(.267f,.129f,end)),.057f,out _);
        return Join(torso,limb,.146f,out leg);
    }

    // Surface nets: average the edge crossings per active cell and join neighboring cells.
    // Evaluate the normal on the smooth field so it remains continuous through the joints.
    static Mesh Surface(string name,Vector3 min,Vector3 max,float step,Func<Vector3,float> field)
    {
        var pos=new List<Vector3>();
        var norm=new List<Vector3>();
        var tris=new List<int>();
        int nx=CeilToInt((max.x-min.x)/step)+1,ny=CeilToInt((max.y-min.y)/step)+1,nz=CeilToInt((max.z-min.z)/step)+1;
        int[] stride={1,nx,nx*ny};
        var distance=new float[nx*ny*nz];
        var ids=new int[distance.Length];
        var corner=new Vector3[8];
        var offset=new int[8];
        for(int k=0;k<8;k++){
            corner[k]=V(k&1,(k>>1)&1,k>>2);
            offset[k]=(k&1)+((k>>1)&1)*nx+(k>>2)*nx*ny;
        }
        for(int z=0,i=0;z<nz;z++)
        for(int y=0;y<ny;y++)
        for(int x=0;x<nx;x++)distance[i++]=field(min+step*V(x,y,z));
        float e=step*.48f;
        float Delta(Vector3 p,Vector3 delta)=>field(p+delta)-field(p-delta);
        for(int z=0;z<nz-1;z++)
        for(int y=0;y<ny-1;y++)
        for(int x=0;x<nx-1;x++){
            int i=x+nx*(y+ny*z);
            int mask=0;
            for(int c=0;c<8;c++) if(distance[i+offset[c]]<0)mask|=1<<c;
            if(mask==0||mask==255)continue;
            Vector3 v=Vector3.zero;
            int hits=0;
            for(int c=0;c<8;c++)
            for(int axis=0;axis<3;axis++){
                int end=c|(1<<axis);
                if(end==c || ((mask>>c)&1)==((mask>>end)&1))continue;
                float a=distance[i+offset[c]],b=distance[i+offset[end]];
                v+=Vector3.Lerp(corner[c],corner[end],a/(a-b));hits++;
            }
            v=min+step*(V(x,y,z)+v/hits);
            ids[i]=pos.Count;
            pos.Add(v);
            norm.Add(V(Delta(v,V(e)),Delta(v,V(0,e)),Delta(v,V(0,0,e))).normalized);
            for(int axis=0;axis<3;axis++){
                if((distance[i]<0)==(distance[i+stride[axis]]<0))continue;
                int a=stride[(axis+1)%3],b=stride[(axis+2)%3];
                if(distance[i]>=0)(a,b)=(b,a);
                tris.AddRange(new[]{ids[i],ids[i-a],ids[i-a-b],ids[i],ids[i-a-b],ids[i-b]});
            }
        }
        if(pos.Count>65000)throw new Exception(name+" mesh too dense: "+pos.Count);
        Debug.Log("PIROG "+name+" vertices "+pos.Count);
        return new Mesh{name=name,vertices=pos.ToArray(),triangles=tris.ToArray(),normals=norm.ToArray()};
    }

    void Bind(Mesh mesh, Transform parent,Transform[] bones,int pattern,Func<Vector3,(BoneWeight,float)> weights,string coatColor=Ginger)
    {
        var t=Node(parent,mesh.name);
        var skin=t.gameObject.AddComponent<SkinnedMeshRenderer>();
        var data=new List<Vector4>();
        mesh.bindposes=bones.Select(b=>b.worldToLocalMatrix*t.localToWorldMatrix).ToArray();
        mesh.boneWeights=mesh.vertices.Select(p=>{
            var (w,mask)=weights(p);
            data.Add(new Vector4(p.x,p.y,p.z,mask));
            return w;
        }).ToArray();
        mesh.SetUVs(0,data);
        skin.sharedMesh=Save(mesh,mesh.name+".asset");
        skin.bones=bones;
        skin.rootBone=parent;
        skin.localBounds=new Bounds(Vector3.zero,Vector3.one*4);
        skin.sharedMaterial=Paint(coatColor,pattern);
        skin.quality=SkinQuality.Bone4;
    }

    void Sculpt()
    {
        Pose(0,0);
        var face=Surface("HeadFur",V(-1,-.78f,-.79f),V(1,1.12f,.79f),.015f,p=>Skull(p,out _,out _));
        Bind(face,head,new[]{head,ears[0],ears[1]},1,p=>{
            Skull(p,out var w,out var pink);
            w*=Ease(.34f,.69f,p.y);
            return (new BoneWeight{boneIndex0=0,weight0=1-w,boneIndex1=p.x<0?1:2,weight1=w},pink);
        });
        var coat=Surface("BodyFur",V(-.71f,-.08f,-.98f),V(.71f,1.55f,1.07f),.016f,p=>Trunk(p,out _));
        Bind(coat,air,new[]{body}.Concat(thighs).Concat(shins).Concat(feet).Append(belly).ToArray(),2,p=>{
            Trunk(p,out float w);
            int k=(p.x<0?0:1)+(p.z<0?0:2);
            float upper=Ease(.39f,.82f,p.y);
            float foot=Ease(.39f,.185f,p.y);
            // Stabilize the belly between the legs when the spine pivots into a sit.
            float ventral=Ease(.90f,.45f,p.y)*(1-w)*Ease(.78f,.165f,p.z);
            var weights=new BoneWeight{boneIndex0=0,weight0=1-w-ventral,
                boneIndex1=1+k,weight1=upper*w,boneIndex2=5+k,weight2=(1-upper-foot)*w,
                boneIndex3=9+k,weight3=foot*w};
            if(ventral>0){
                // Upper arm and foot are never both active, so four influences suffice.
                if(foot==0){ weights.boneIndex3=13; weights.weight3=ventral; }
                else { weights.boneIndex1=13; weights.weight1=ventral; }
            }
            return (weights,w);
        });
    }
}
