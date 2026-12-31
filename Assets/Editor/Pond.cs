using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Linq;
using static UnityEngine.Mathf;

public partial class Kitten
{
    // Mint has its own proportions, bind pose and animations. Only the procedural
    // mesh utilities and the runtime clip names are shared with Pirog.
    const string Moss="73af3d", Forest="223c25";

    static float MintSkull(Vector3 p,out float ear,out float pink)
    {
        p.x=Abs(p.x);
        // Wide jaw and continuous brow ridges, with the mouth set into the muzzle.
        float skull=Ellipse(p-V(0,.016f,.02f),.829f,.61f,.645f);
        skull=Join(skull,Ellipse(p-V(.411f,-.127f,-.125f),.466f,.386f,.534f),.18f,out _);
        skull=Join(skull,Ellipse(p-V(0,-.173f,-.47f),.716f,.332f,.344f),.115f,out _);
        skull=Join(skull,Ellipse(p-V(.344f,.20f,-.396f),.347f,.296f,.303f),.127f,out _);
        float t=Clamp01((Min(p.y,.736f)-.19f)/.599f);
        float u=p.x-.485f-.277f*t;
        float z=p.z-.052f-.054f*t+.16f*u;
        float w=.356f*(1-t)+.048f;
        float outside=p.y<.736f ? Sqrt(u*u+2.04f*z*z)-w :
            Sqrt(u*u+2.04f*z*z+Pow(p.y-.689f,2))-.092f;
        outside=-Join(-outside,p.y-.16f,.145f,out _);
        float inside=Sqrt(u*u+1.68f*Pow(z+.58f*w+.033f,2)+Pow(Max(.452f-p.y,0)*1.37f,2))-w+.065f;
        outside=-Join(-outside,inside,.043f,out var blush);
        var value=Join(skull,outside,.095f,out ear);
        pink=ear*blush*Ease(.32f,.5f,p.y);
        return value;
    }

    static float MintBody(Vector3 p,out float leg)
    {
        // A pear-shaped back with broad haunches and a low, nearly flat belly.
        float core=Ellipse(p-V(0,.61f,.258f),.698f,.584f,1.003f);
        core=Join(core,Ellipse(p-V(0,.59f,-.385f),.646f,.497f,.667f),.22f,out _);
        p.x=Abs(p.x);
        bool front=p.z<0;
        var foot=V(front?.405f:.474f,.131f,front?-.966f:.453f);
        Vector3 shoulder=front?V(.435f,.56f,-.481f):V(.478f,.509f,.681f);
        var axis=shoulder-foot;
        float t=Clamp01(Vector3.Dot(p-foot,axis)/axis.sqrMagnitude);
        var q=p-foot-axis*t;
        float limb=V(q.x,q.y*1.21f,q.z).magnitude-Lerp(.156f,front?.226f:.294f,t);
        if(!front)limb=Join(limb,Ellipse(p-V(.464f,.515f,.689f),.314f,.368f,.423f),.068f,out _);
        var paw=p-foot;
        float pad=Ellipse(paw,.222f,.134f,.249f);
        for(int i=-1;i<=1;i++)
            pad=Join(pad,Ellipse(paw-V(i*.129f,-.008f,-.182f+Abs(i)*.04f),.098f,.114f,.146f),.026f,out _);
        limb=Join(limb,pad,.057f,out _);
        return Join(core,limb,.131f,out leg);
    }

    static float MintDepth(float x,float y){
        float near=-1,far=-.35f;
        for(int j=0;j<15;j++){
            float mid=(near+far)/2;
            if(MintSkull(V(x,y,mid),out _,out _)>0)near=mid;
            else far=mid;
        }
        return near;
    }

    void MintFace()
    {
        head=Node(air,"Head");
        for(int k=0;k<2;k++){
            int s=k*2-1;
            string id=k==0?"L":"R";
            ears[k]=Node(head,"Ear "+id,V(s*.579f,.396f,.04f));
            var center=V(.34f*s,.138f,-.656f);
            var eye=eyes[k]=Node(head,"Eye "+id,center);
            var lid=lids[k]=Node(head,"Lid "+id,center);
            eye.localRotation=lid.localRotation=Quaternion.Euler(0,-s*13,0);
            Part(eye,"Amber",V(),V(.279f,.187f,.125f),Moss,13);
            Stroke(lid,"MintLid"+id,Forest,V(-.212f,0,-.021f),V(0,-.092f,-.128f),V(.212f,0,-.021f),.019f);
            string name="MintArch"+id;
            var arch=Rings(name,10,36,(a,t)=>{
                float x=s*Lerp(.109f,.568f,t);
                float y=.298f+.078f*Sin(PI*t)-.034f*t;
                float depth=MintDepth(x,y);
                float r=.014f*Pow(Max(0,Sin(PI*t)),.55f);
                return V(x,y+Cos(a)*r,depth+Sin(a)*r);
            });
            Part(head,name,V(),Vector3.one,"476d25",5,Save(arch,name+".asset"));
            Part(head,"Nostril "+id,V(.071f*s,-.089f,-.803f),V(.019f,.026f,.009f),"34582a",0,null,-s*20);
            for(int j=0;j<3;j++){
                float a=.54f+.044f*j;
                float y=-.11f+.043f*(j%2);
                Part(head,"Gold "+id+j,V(s*a,y,MintDepth(a,y)),Vector3.one*(j==1?.019f:.015f),"d8e779");
            }
        }
        // A shallow, asymmetric grin traced directly over the sculpted jaw.
        for(int layer=0;layer<2;layer++){
            string label=layer==0?"MintLip":"MintGrin";
            var curve=Rings(label,12,64,(a,t)=>{
                float x=Lerp(-.551f,.572f,t);
                float y=-.281f+.321f*x*x+.038f*x-(layer==0?.031f:0);
                float near=MintDepth(x,y);
                float r=(layer==0?.038f:.017f)*Pow(Max(0,Sin(t*PI)),.36f);
                return V(x,y+Cos(a)*r,near-.004f+Sin(a)*r*.53f);
            });
            Part(head,label,V(),Vector3.one,layer==0?"cb7737":Forest,5,Save(curve,label+".asset"));
        }
        var fang=Rings("MintFang",16,14,(a,t)=>{
            float r=.048f*Pow(1-t,.72f)*Min(1,t*8);
            return V(Cos(a)*r,-t*.095f,Sin(a)*r*.6f+.029f*t);
        });
        Part(head,"Little fang",V(.311f,-.231f,-.789f),Vector3.one,"fff3cd",0,Save(fang,"MintFang.asset"));
    }

    void MintModel()
    {
        ball=AssetDatabase.LoadAssetAtPath<Mesh>(Folder+"Round.asset");
        root=Node(null,"Mint");
        air=Node(root,"Spine");
        body=Node(air,"Torso");belly=Node(air,"Belly");neck=Node(air,"Collar");
        MintFace();
        for(int i=0;i<4;i++){
            thighs[i]=Node(air,"Haunch "+i);
            shins[i]=Node(air,"Leg "+i);
            feet[i]=Node(air,"Foot "+i);
            for(int j=-1;j<=1;j++)
                Part(feet[i],"Bean "+j,V(j*.129f,-.109f,-.178f+Abs(j)*.038f),V(.05f,.014f,.061f),"c67c52");
            Part(feet[i],"Pad",V(0,-.121f,.019f),V(.105f,.017f,.089f),"d59162");
        }
        for(int i=0;i<N;i++)tail[i]=Node(air,"Tail "+i,V(0,i*.12f));
        var plume=Rings("MintTail",24,(N-1)*4,(a,h)=>{
            float r=(.145f-.054f*SmoothStep(0,1,h))*Sqrt(Max(0,1-Pow(Max(0,(h-.944f)/.056f),2)));
            return V(Cos(a)*r,h*(N-1)*.12f,Sin(a)*r);
        });
        Bind(plume,air,tail,12,p=>{
            float u=Clamp(p.y/.12f,0,N-1);
            return (new BoneWeight{boneIndex0=FloorToInt(u),boneIndex1=CeilToInt(u),
                weight0=1-(u-Floor(u)),weight1=u-Floor(u)},u/(N-1));
        },Moss);
        MintPose(0,0);
        var face=Surface("MintSkull",V(-1,-.68f,-.915f),V(1,.968f,.79f),.015f,p=>MintSkull(p,out _,out _));
        Bind(face,head,new[]{head,ears[0],ears[1]},10,p=>{
            MintSkull(p,out var w,out var pink);
            w*=Ease(.29f,.68f,p.y);
            return (new BoneWeight{boneIndex0=0,weight0=1-w,boneIndex1=p.x<0?1:2,weight1=w},pink);
        },Moss);
        var coat=Surface("MintCoat",V(-.92f,-.12f,-1.43f),V(.92f,1.39f,1.38f),.018f,p=>MintBody(p,out _));
        Bind(coat,air,new[]{body}.Concat(thighs).Concat(shins).Concat(feet).Append(belly).ToArray(),11,p=>{
            MintBody(p,out var w);
            int k=(p.x<0?0:1)+(p.z<0?0:2);
            float upper=Ease(.34f,.60f,p.y);
            float foot=Ease(.34f,.16f,p.y);
            float ventral=Ease(.58f,.17f,p.y)*(1-w);
            return (new BoneWeight{boneIndex0=0,weight0=1-w-ventral,boneIndex1=13,weight1=ventral,
                boneIndex2=5+k,weight2=(1-upper-foot)*w,boneIndex3=foot>0?9+k:1+k,weight3=(upper+foot)*w},w);
        },Moss);
    }

    [MenuItem("Pepepet/Build and render pond cat")]
    public static void Pond(){
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        EditorSceneManager.OpenScene(Scene);
        Object.DestroyImmediate(Object.FindFirstObjectByType<Pirog>().gameObject);
        var cat=new Kitten();
        cat.MintModel();
        if(!AssetDatabase.IsValidFolder("Assets/Pirog/MintClips"))AssetDatabase.CreateFolder("Assets/Pirog","MintClips");
        var anim=cat.root.gameObject.AddComponent<Animation>();
        anim.playAutomatically=false;
        anim.cullingType=AnimationCullingType.AlwaysAnimate;
        for(int i=0;i<Pirog.Moves.Length;i++){
            var clip=cat.Bake(i,true);
            anim.AddClip(clip,clip.name);
            if(i==0)anim.clip=clip;
        }
        cat.MintPose(0,0);
        cat.root.gameObject.AddComponent<Pirog>();
        AssetDatabase.SaveAssets();
        PrefabUtility.SaveAsPrefabAsset(cat.root.gameObject,Folder+"Mint.prefab");
        Capture(!System.Environment.GetCommandLineArgs().Contains("-proof"),true);
    }
}
