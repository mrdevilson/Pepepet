using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System;
using System.Linq;
using System.Collections.Generic;
using static UnityEngine.Mathf;

// Rebuildable sculpture. Coordinates in cat space: nose towards -Z, paws rest on Y=0.
public partial class Kitten
{
    const string Folder="Assets/Pirog/";
    const string Ginger="ffa043", Milk="fff2d5", Ink="402332", Rose="ff8175", Green="19bcac";
    static Vector3 V(float x=0,float y=0,float z=0)=>new Vector3(x,y,z);
    Transform root,head,body,belly,neck,air;
    Transform[] ears=new Transform[2], eyes=new Transform[2], lids=new Transform[2];
    Transform[] thighs=new Transform[4],shins=new Transform[4],feet=new Transform[4];
    const int N=26;
    Transform[] tail=new Transform[N];
    Dictionary<string,Material> paints=new();
    Mesh ball;

    static Transform Node(Transform parent,string name,Vector3 p=default)
    {
        var t=new GameObject(name).transform;
        t.SetParent(parent,false);
        t.localPosition=p;
        return t;
    }

    static T Save<T>(T value,string file) where T:UnityEngine.Object
    {
        string path=Folder+file;
        var prev=AssetDatabase.LoadAssetAtPath<T>(path);
        if(prev!=null){
            if(value is Mesh source && prev is Mesh dest){
                // CopySerialized can retain the previous native vertex buffer after a topology change.
                dest.Clear(false);
                dest.vertices=source.vertices;
                dest.normals=source.normals;
                var uv=new List<Vector4>();
                source.GetUVs(0,uv);
                dest.SetUVs(0,uv);
                dest.triangles=source.triangles;
                if(source.bindposeCount>0){
                    dest.bindposes=source.bindposes;
                    dest.boneWeights=source.boneWeights;
                }
                dest.RecalculateBounds();
            } else EditorUtility.CopySerialized(value,prev);
            EditorUtility.SetDirty(prev);
            return prev;
        }
        AssetDatabase.CreateAsset(value,path);
        return value;
    }

    Material Paint(string rgb,int pattern=0)
    {
        string name=rgb+"_"+pattern;
        if(!paints.TryGetValue(name,out var mat)){
            ColorUtility.TryParseHtmlString("#"+rgb,out var tint);
            mat=new Material(Shader.Find("Pirog/Velvet")){color=tint,name=name};
            mat.SetFloat("_Kind",pattern);
            paints[name]=mat=Save(mat,name+".mat");
        }
        return mat;
    }

    // Smooth, closed surface of horizontal rings. The seam wraps without duplicating vertices.
    static Mesh Rings(string name,int m,int n,Func<float,float,Vector3> shape)
    {
        var vs=new List<Vector3>();
        var uv=new List<Vector2>();
        var tris=new List<int>();
        for(int j=0;j<=n;j++)
        for(int k=0;k<m;k++){
            float h=(float)j/n,a=2*PI*k/m;
            vs.Add(shape(a,h));
            uv.Add(new Vector2((float)k/m,h));
            if(j==n)continue;
            int l=j*m+k,r=j*m+(k+1)%m;
            tris.AddRange(new[]{l,l+m,r,r,l+m,r+m});
        }
        var mesh=new Mesh{name=name,vertices=vs.ToArray(),uv=uv.ToArray(),triangles=tris.ToArray()};
        mesh.RecalculateNormals();
        var normals=mesh.normals;
        for(int k=0;k<m;k++){
            normals[k]=Vector3.down;
            normals[n*m+k]=Vector3.up;
        }
        mesh.normals=normals;
        return mesh;
    }

    static Mesh Oval(string name,float power,float fullness,int m=36,int n=24)
    {
        return Save(Rings(name,m,n,(a,h)=>{
            float b=PI*(h-.5f);
            float y=Sign(Sin(b))*Pow(Abs(Sin(b)),power);
            float r=Pow(Max(0,Cos(b)),power);
            return V(Cos(a)*r*(1-fullness*y),y,Sin(a)*r);
        }),name+".asset");
    }

    Transform Part(Transform parent,string name,Vector3 pos,Vector3 size,string color,int kind=0,Mesh mesh=null,float tilt=0)
    {
        var t=Node(parent,name,pos);
        t.localScale=size;
        t.localRotation=Quaternion.Euler(0,0,tilt);
        t.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh?mesh:ball;
        t.gameObject.AddComponent<MeshRenderer>().sharedMaterial=Paint(color,kind);
        return t;
    }

    // Swept curves for the muzzle, whiskers and smiling eyes.
    void Stroke(Transform parent,string name,string color,Vector3 start,Vector3 mid,Vector3 end,float radius)
    {
        var mesh=Rings(name,10,18,(a,t)=>{
            Vector3 p=Vector3.Lerp(Vector3.Lerp(start,mid,t),Vector3.Lerp(mid,end,t),t);
            Vector3 dir=Vector3.Lerp(mid-start,end-mid,t).normalized;
            Vector3 b=Vector3.Cross(dir,Vector3.forward).normalized;
            float width=radius*Min(1,18*Min(t,1-t))*(name.StartsWith("Whisker")?1.3f-t:1);
            return p+width*(Cos(a)*b+Sin(a)*Vector3.Cross(b,dir));
        });
        Part(parent,name,V(),Vector3.one,color,0,Save(mesh,name+".asset"));
    }

    void Face()
    {
        head=Node(air,"Head");
        for(int k=0;k<2;k++){
            int s=2*k-1;
            string id=s<0?"L":"R";
            ears[k]=Node(head,"Ear "+id,V(s*.56f,.48f,0));
            for(int j=0;j<3;j++){
                float x=(j-1)*.064f;
                float height=j==1?.181f:.131f;
                var tuft=Rings("Wisp"+id+j,16,14,(a,t)=>{
                    float r=.079f*Pow(1-t,.88f)*Min(1,t*4);
                    return V(s*(x*(.86f+t)+t*t*.036f)+Cos(a)*r,height*t,Sin(a)*r*.62f-.032f*t);
                });
                Part(ears[k],"Wisp "+j,V(0,.011f,-.087f),Vector3.one,Milk,0,Save(tuft,tuft.name+".asset"));
            }
            for(int j=0;j<3;j++){
                float x=j==1?.219f:.173f;
                float y=j==2?-.21f:-.167f;
                Part(head,"Freckle "+id+j,V(s*x,y,j==1?-.728f:-.745f),Vector3.one*.011f,"ce8a61");
            }
            var eye=eyes[k]=Node(head,"Eye "+id,V(s*.361f,-.012f,-.629f));
            eye.localRotation=Quaternion.Euler(0,-s*19,0);
            Part(eye,"Iris",V(),V(.143f,.176f,.066f),Ink,4);
            Part(eye,"Light",V(-.036f,.065f,-.059f),Vector3.one*.039f,"ffffff",5);
            Part(eye,"Spark",V(.046f,-.064f,-.052f),Vector3.one*.016f,Milk,5);
            lids[k]=Node(head,"Lid "+id,eye.localPosition);
            lids[k].localRotation=eye.localRotation;
            Stroke(lids[k],"Happy"+id,Ink,V(-.124f,0,-.02f),V(0,.122f,-.033f),V(.124f,0,-.02f),.021f);
            Part(head,"Brow "+id,V(s*.39f,.226f,-.579f),V(.077f,.031f,.032f),Milk,0,null,-s*14);
            Part(head,"Muzzle "+id,V(.112f*s,-.192f,-.646f),V(.18f,.129f,.107f),Milk);
            Stroke(head,"Smile"+id,Ink,V(0,-.176f,-.743f),V(s*.072f,-.275f,-.792f),V(s*.139f,-.196f,-.748f),.012f);
            for(int j=0;j<3;j++){
                Stroke(head,"Whisker"+id+j,"79402f",V(.61f*s,-.139f-j*.071f,-.50f),
                    V(.836f*s,-.08f-.111f*j,-.5f),V((1.02f-.041f*j)*s,-.034f-.157f*j,-.425f),.007f);
            }
        }
        Part(head,"Nose",V(0,-.139f,-.749f),V(.073f,.048f,.046f),"783644",0,Oval("Nose",.9f,-.32f));
        Part(head,"Nose shine",V(-.017f,-.12f,-.789f),V(.024f,.009f,.009f),Rose,5);
    }

    void Tail()
    {
        var t=Node(air,"Plume");
        var skin=t.gameObject.AddComponent<SkinnedMeshRenderer>();
        const int sides=24;
        var mesh=Rings("Tail",sides,4*(N-1),(a,h)=>{
            float r=(.118f+.049f*Sin(h*PI*.85f))*Sqrt(Max(0,1-Pow(Max(0,(h-.92f)/.08f),2)));
            return V(Cos(a)*r,h*(N-1)*.12f,Sin(a)*r);
        });
        for(int i=0;i<N;i++)tail[i]=Node(air,"Tail "+i,V(0,i*.12f));
        mesh.bindposes=tail.Select(b=>b.worldToLocalMatrix*t.localToWorldMatrix).ToArray();
        mesh.boneWeights=mesh.uv.Select(u=>{
            float k=u.y*(N-1);
            return new BoneWeight{boneIndex0=FloorToInt(k),boneIndex1=CeilToInt(k),weight0=1-(k-Floor(k)),weight1=k-Floor(k)};
        }).ToArray();
        skin.sharedMesh=Save(mesh,"Tail.asset");
        skin.bones=tail;
        skin.rootBone=air;
        skin.localBounds=new Bounds(Vector3.zero,Vector3.one*7);
        skin.sharedMaterial=Paint(Ginger,3);
    }

    void Model()
    {
        ball=Oval("Round",1,0);
        root=Node(null,"Pirog");
        air=Node(root,"Spine");
        body=Node(air,"Torso");
        belly=Node(air,"Belly");

        neck=Node(air,"Collar");
        Part(neck,"Ribbon",V(),V(.517f,.146f,.528f),Green,7,Oval("Ribbon",.66f,0));
        Part(neck,"Clasp",V(0,-.09f,-.523f),V(.072f,.088f,.044f),"086466");
        Part(neck,"Bell",V(0,-.161f,-.555f),Vector3.one*.111f,"ffbe29",8);
        Part(neck,"Detail",V(0,-.185f,-.663f),Vector3.one*.020f,"8b461e");
        Part(neck,"Gleam",V(-.033f,-.119f,-.651f),Vector3.one*.023f,Milk,5);
        Face();
        Tail();
        for(int i=0;i<4;i++){
            thighs[i]=Node(air,"Haunch "+i);
            shins[i]=Node(air,"Leg "+i);
            var f=feet[i]=Node(air,"Foot "+i);

            for(int j=-1;j<=1;j++) Part(f,"Bean "+j,V(.095f*j,-.119f,-.129f+.024f*Abs(j)),V(.034f,.012f,.041f),Rose);
            Part(f,"Pad",V(0,-.123f,.019f),V(.078f,.012f,.06f),Rose);
        }
        Sculpt();
    }
}
