using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.IO;
using System.Linq;
using static UnityEngine.Mathf;

public partial class Kitten
{
    // The orange cat has a continuous weighted coat. Keep the underside and
    // torso in one coordinate system as the cat changes from four feet to two.
    static void OrangeStep(Transform root,string clip,float t){
        var rig=root.Find("Spine");
        if(clip.StartsWith("Idle")) {OrangeRest(rig,clip,t);return;}
        if(clip=="Pivot"){
            float progress=Ease(0,1,t);
            rig.localRotation=Quaternion.Euler(0,-24*progress,0);
            rig.Find("Head").localRotation=Quaternion.Euler(-10,-12*(1-progress),0);
            rig.localPosition+=V(0,.06f*Sin(t*PI),0);
            for(int i=0;i<2;i++)rig.Find("Foot "+i).localPosition+=V(0,.099f*Sin(t*PI)*(1+(i==0?1:-1)*Sin(2*PI*t)));
            return;
        }
        bool reach=clip=="Reach",mount=clip=="Mount";
        float u=reach?Ease(.10f,.96f,t):mount?Ease(.90f,.09f,t):1;
        float arms=reach?Ease(0,.86f,t):mount?Ease(.82f,.04f,t):1;
        float rear=reach?Ease(.21f,1,t):mount?Ease(.99f,.29f,t):1;
        float phase=clip=="Climb"?t:0,a=2*PI*phase;
        float vault=mount?Pow(Sin(t*PI),2):0;
        rig.localRotation=Quaternion.Euler(0,46*u,0);
        var pivot=V(0,.884f,.049f);
        var turn=Quaternion.Euler(56*u,0,-4*u*Sin(a));
        var center=pivot+V(.038f*Sin(a)*u,.061f*u+.029f*u*Cos(2*a)+.09f*vault,-.051f*u);
        foreach(var name in new[]{"Torso","Belly"}){
            var bone=rig.Find(name);
            bone.localPosition=center+turn*(bone.localPosition-pivot);
            bone.localRotation=turn*bone.localRotation;
        }
        var face=rig.Find("Head");
        face.localPosition+=V(.054f*Sin(a)*u,(.382f+.026f*Cos(2*a))*u+.096f*vault,.653f*u);
        face.localRotation=Quaternion.Slerp(face.localRotation,Quaternion.Euler(11,-6,4*Sin(a)),u);
        rig.Find("Collar").localPosition+=V(0,.338f*u,.203f*u);
        rig.Find("Collar").localRotation=Quaternion.Euler(-9-17*u,0,0);
        for(int i=0;i<4;i++){
            bool front=i<2;
            int side=2*(i%2)-1;
            float p=Repeat(phase+(side==1?.5f:0)+.145f+(front?0:.46f),1);
            float r=Max(0,(p-.56f)/.44f);
            float slide=.98f*(.28f-p+r-Sin(2*PI*r)/(2*PI)), curl=Pow(Sin(PI*r),2);
            var foot=rig.Find("Foot "+i);
            var joint=rig.Find("Haunch "+i);
            var elbow=rig.Find("Leg "+i);
            float weight=front?arms:rear;
            var target=front?V(.39f*side,1.40f+slide,-1.078f+.145f*curl):V(.33f*side,.453f+slide,-.794f+.149f*curl);
            joint.localPosition=center+turn*(joint.localPosition-pivot);
            joint.localRotation=turn*joint.localRotation;
            var bend=(target+joint.localPosition)*.5f+V(side*.153f,front?-.163f:.127f,.084f);
            elbow.localPosition=Vector3.Lerp(elbow.localPosition,bend,weight);
            elbow.localRotation=Quaternion.Slerp(elbow.localRotation,Quaternion.FromToRotation(Vector3.down,target-bend),weight);
            foot.localPosition=Vector3.Lerp(foot.localPosition,target,weight);
            foot.localRotation=Quaternion.Euler((front?46-26*curl:36-20*curl)*weight,0,0);
            float grip=Ease(.32f,.8f,weight)*(1-.9f*curl);
            foot.Find("Claws").localScale=V(1,Max(.001f,grip),Max(.001f,grip));
        }
        var anchor=center+turn*V(0,-.015f,.565f);
        var ctrl=anchor+V(.12f,-.278f,.46f);
        var tip=V(.36f+.11f*Sin(a-.5f),.867f+.131f*Cos(a),1.301f);
        for(int i=0;i<N;i++){
            var tail=rig.Find("Tail "+i);
            float k=(float)i/(N-1);
            var q=Cubic(anchor,ctrl,V(.36f,.065f,1.26f),tip,k);
            tail.localPosition=Vector3.Lerp(tail.localPosition,q,rear);
        }
        TailFrames(rig);
    }

    static void TailFrames(Transform rig){
        // Parallel transport along the centerline avoids flattening and twists.
        var axis=Vector3.right;
        for(int i=0;i<N;i++){
            var tangent=(rig.Find("Tail "+Min(i+1,N-1)).localPosition-rig.Find("Tail "+Max(0,i-1)).localPosition).normalized;
            axis=Vector3.ProjectOnPlane(axis,tangent).normalized;
            rig.Find("Tail "+i).localRotation=Quaternion.LookRotation(Vector3.Cross(axis,tangent),tangent);
        }
    }

    static void OrangeRest(Transform rig,string clip,float t){
        float a=t*2*PI;
        float Envelope(float l,float p,float r,float h)=>Ease(l,p,t)*Ease(h,r,t);
        var face=rig.Find("Head");
        var left=face.Find("Ear L"); var right=face.Find("Ear R");
        var breath=.019f*Sin(a*2);
        face.localPosition+=V(0,breath);
        rig.Find("Torso").localPosition+=V(0,breath*.69f);
        float shut=0,swish=0;
        if(clip=="IdleListen"){
            float perk=Envelope(.11f,.25f,.61f,.88f),tilt=Envelope(.26f,.4f,.59f,.8f);
            face.localRotation*=Quaternion.Euler(13*perk,-21*perk,-14*tilt);
            face.localPosition+=V(.044f*tilt,.077f*perk);
            left.localRotation*=Quaternion.Euler(0,-19*perk,24*Pulse(t,.11f,.18f,.29f));
            right.localRotation*=Quaternion.Euler(-11*perk,18*perk,-18*Pulse(t,.03f,.09f,.17f));
            shut=Pulse(t,.77f,.81f,.86f);
        }else if(clip=="IdleDoze"){
            float sleep=Envelope(.04f,.54f,.67f,.821f),wake=Pulse(t,.69f,.815f,.931f);
            face.localPosition+=V(-.064f*sleep,-.236f*sleep+.082f*wake,-.1f*sleep);
            face.localRotation*=Quaternion.Euler(-14*sleep+11*wake,0,12*sleep);
            right.localRotation*=Quaternion.Euler(0,0,-18*sleep);
            left.localRotation*=Quaternion.Euler(0,0,18*sleep);
            shut=Max(Envelope(.20f,.43f,.69f,.746f),Pulse(t,.82f,.86f,.90f));
        }else if(clip=="IdleTail"){
            float glance=Envelope(.20f,.42f,.63f,.91f);
            face.localRotation*=Quaternion.Euler(-5*glance,-48*glance,-6*glance);
            right.localRotation*=Quaternion.Euler(-12*glance,17*glance,-16*glance);
            swish=Envelope(.075f,.36f,.62f,.938f);
            shut=Pulse(t,.71f,.745f,.781f);
        }else{
            float f=Envelope(.06f,.24f,.68f,.90f);
            float tap=Pulse(t,.18f,.315f,.44f)+.66f*Pulse(t,.44f,.535f,.665f);
            face.localPosition+=V(.039f*f,-.06f*f);
            face.localRotation*=Quaternion.Euler(-15*f,-16*f,-8*tap);
            rig.Find("Foot 1").localPosition+=V(.04f,.166f,-.149f)*tap;
            rig.Find("Leg 1").localPosition+=V(.019f,.064f,-.094f)*tap;
            rig.Find("Foot 0").localPosition+=V(0,.068f,0)*Pulse(t,.69f,.74f,.84f);
            shut=Pulse(t,.42f,.465f,.51f);
        }
        foreach(string id in new[]{"L","R"}){
            face.Find("Eye "+id).localScale=shut>.74f?Vector3.one*.001f:V(1,1-shut,1);
            face.Find("Lid "+id).localScale=Vector3.one*(shut>.74f?1:.001f);
        }
        for(int i=0;i<N;i++){
            float k=(float)i/(N-1);
            var tail=rig.Find("Tail "+i);
            tail.localPosition+=k*k*V(.159f*Sin(a)+.48f*swish,.062f*Sin(a*2)-.35f*swish,-.63f*swish);
        }
        TailFrames(rig);
    }

    // The standing bind pose is too different from a vertical hold for linear
    // skinning at the armpits. Bake a continuous surface around the moving bones.
    static Mesh OrangeVerticalCoat(Transform spine){
        var torso=spine.Find("Torso");
        var inv=Quaternion.Inverse(torso.localRotation);
        var center=torso.localPosition;
        Vector3[] a=new Vector3[4],b=new Vector3[4],c=new Vector3[4];
        Quaternion[] local=new Quaternion[4];
        for(int i=0;i<4;i++){
            a[i]=spine.Find("Haunch "+i).localPosition;
            b[i]=spine.Find("Leg "+i).localPosition;
            var f=spine.Find("Foot "+i);
            c[i]=f.localPosition;local[i]=Quaternion.Inverse(f.localRotation);
        }
        float Segment(Vector3 p,Vector3 o,Vector3 e,float r,float end,out float h){
            Vector3 d=e-o;
            h=Clamp01(Vector3.Dot(p-o,d)/Max(.001f,d.sqrMagnitude));
            return (p-o-h*d).magnitude-Lerp(r,end,h);
        }
        float Distance(Vector3 p,out Vector4 paint){
            var q=inv*(p-center);
            float radial=q.x*q.x/.2704f+q.z*q.z/.778f;
            float core=(Pow(Pow(radial,1/.91f)+Pow(Abs(q.y/.534f),2/.91f),.455f)-1)*.52f;
            var rest=V(0,.884f,.049f)+Quaternion.Euler(6.854f,0,0)*q;
            paint=new Vector4(rest.x,rest.y,rest.z,0);
            if(Abs(p.x)<.045f)return core;
            for(int i=p.x>0?1:0;i<4;i+=2){
                bool fore=i<2;
                float upper=Segment(p,a[i],b[i],fore?.192f:.238f,fore?.134f:.161f,out var u);
                float lower=Segment(p,b[i],c[i],fore?.14f:.153f,.118f,out var v);
                float limb=Join(upper,lower,.043f,out var f);
                if((p-c[i]).sqrMagnitude<.135f)
                    limb=Join(limb,Paw(local[i]*(p-c[i])),.055f,out _);
                core=Join(core,limb,.115f,out var weight);
                float along=Lerp(.83f-.36f*u,.47f-.34f*v,f);
                var stain=new Vector4(p.x,along,fore?-.44f:.45f,1);
                paint=Vector4.Lerp(paint,stain,weight);
            }
            return core;
        }
        var mesh=Surface("Climbing coat",V(-.93f,-.28f,-1.39f),V(.93f,2.28f,1.13f),.025f,p=>Distance(p,out _));
        mesh.SetUVs(0,mesh.vertices.Select(p=>{Distance(p,out var uv);return uv;}).ToList());
        return mesh;
    }

    static void AddClaws(Transform rig){
        var mesh=Rings("Ivory hook",12,14,(a,t)=>{
            float radius=.023f*Pow(1-t,.74f)*Min(1,t*14);
            return V(radius*Cos(a),radius*Sin(a)-.04f*t*t,.152f*t);
        });
        mesh.RecalculateNormals();
        var material=new Material(Shader.Find("Pirog/Velvet")){color=new Color(1,.862f,.576f)};
        material.SetFloat("_Kind",5);
        for(int i=0;i<4;i++){
            var claws=Node(rig.Find("Foot "+i),"Claws",V(0,-.032f,-.189f));
            claws.localScale=V(1,.001f,.001f);
            for(int j=-1;j<=1;j++){
                var tip=Node(claws,"Claw "+j,V(.094f*j,0,.021f*Abs(j)));
                tip.localRotation=Quaternion.Euler(0,180,0);
                tip.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
                tip.gameObject.AddComponent<MeshRenderer>().sharedMaterial=material;
            }
        }
    }

    [MenuItem("Pepepet/Render window climbing for Pirog")]
    public static void OrangeClimb(){
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        EditorSceneManager.OpenScene(Scene);
        var orange=UnityEngine.Object.FindFirstObjectByType<Pirog>().gameObject;
        var anim=orange.GetComponent<Animation>();
        AddClaws(orange.transform.Find("Spine"));
        var skins=orange.GetComponentsInChildren<SkinnedMeshRenderer>().Select(skin=>{
            var mesh=new Mesh{indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
            skin.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            skin.gameObject.AddComponent<MeshRenderer>().sharedMaterial=skin.sharedMaterial;
            skin.enabled=false;
            return (skin,mesh);
        }).ToArray();
        var cam=Camera.main;
        cam.backgroundColor=Color.clear;
        var target=new RenderTexture(448,448,24,RenderTextureFormat.ARGB32){antiAliasing=4};
        var image=new Texture2D(448,448,TextureFormat.RGBA32,false);
        cam.targetTexture=target;
        Directory.CreateDirectory("Frames");
        foreach(var (name,count) in new[]{("Reach",24),("Climb",32),("Mount",30),("Pivot",13),("IdleListen",100),("IdleDoze",100),("IdleTail",100),("IdlePaws",100)}){
            for(int i=0;i<count;i++){
                anim.clip.SampleAnimation(orange,0);
                OrangeStep(orange.transform,name,i/(float)(name=="Pivot"?count-1:count));
                Mesh coat=null;
                foreach(var part in skins){
                    var filter=part.skin.GetComponent<MeshFilter>();
                    if(part.skin.name=="BodyFur" && (name=="Climb" || name=="Mount" || name=="Reach")){
                        coat=OrangeVerticalCoat(orange.transform.Find("Spine"));
                        filter.sharedMesh=coat;
                    } else {
                        filter.sharedMesh=part.mesh;
                        part.skin.BakeMesh(part.mesh);
                    }
                }
                cam.Render();RenderTexture.active=target;
                image.ReadPixels(new Rect(0,0,448,448),0,0);image.Apply();
                File.WriteAllBytes("Frames/"+name+i.ToString("D3")+".png",image.EncodeToPNG());
                if(coat)Object.DestroyImmediate(coat);
            }
        }
        RenderTexture.active=null;cam.targetTexture=null;target.Release();
        EditorSceneManager.OpenScene(Scene);
    }
}
