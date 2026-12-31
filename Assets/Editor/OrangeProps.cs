using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Share the physical props with Pirog. The two skeletons have very different
// proportions so sample the prop joints only and pose the orange cat separately.
public partial class Kitten
{
    // Same quadratic as the two cheek strokes in Kitten.Face. The top edge
    // stays on that W, while the jaw opens between its two fixed corners.
    sealed class GingerSmile {
        const int Count=65;
        readonly Mesh mesh=new Mesh{name="Moving jaw"};
        readonly Vector3[] vertices=new Vector3[4*Count];
        public GingerSmile(Transform head){
            var part=Node(head,"Open smile");
            part.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            var colors=new[]{new Color(.155f,.045f,.077f),new Color(1f,.399f,.45f),new Color(.252f,.078f,.089f)};
            part.gameObject.AddComponent<MeshRenderer>().sharedMaterials=colors.Select(c=>{
                var m=new Material(Shader.Find("Pirog/Velvet")){color=c};
                m.SetFloat("_Kind",5);
                return m;
            }).ToArray();
            mesh.vertices=vertices;
            mesh.subMeshCount=3;
            for(int i=0;i<3;i++){
                var tris=new List<int>();
                for(int j=i*Count;j<(i+1)*Count-1;j++)
                    tris.AddRange(new[]{j,j+1,j+Count,j+Count,j+1,j+Count+1});
                mesh.SetTriangles(tris,i);
            }
            Shape(0);
        }
        public void Shape(float gape) {
            for(int j=0;j<Count;j++){
                float s=2f*j/(Count-1)-1, t=Mathf.Abs(s);
                float x=Mathf.Sign(s)*(.144f*t-.005f*t*t);
                float y=-.176f-.198f*t+.178f*t*t;
                float z=-.743f-.098f*t+.093f*t*t;
                float drop=(y+.449f-.253f*t*t)*gape;
                var upper=V(x,y,z+.004f);
                var lower=V(x,y-drop,z+.004f+drop*.048f);
                var rim=Vector3.Lerp(lower,upper,.074f);
                float tongue=.33f*Mathf.Sqrt(Mathf.Max(0,1-s*s*1.47f));
                vertices[j]=upper;
                vertices[Count+j]=Vector3.Lerp(rim,upper,tongue);
                vertices[2*Count+j]=rim;
                vertices[3*Count+j]=lower;
            }
            mesh.vertices=vertices;
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
        }
    }

    // Bend the existing three toes in the paw's rest space. The inner toe
    // rolls outward around its knuckle and the two others curl under it.
    // All toe tips and beans keep their volume. The wrist supplies the reach.
    static Vector3 PointToe(Vector3 p,float spread) {
        float toes=Ease(.035f,.148f,-p.z)*Ease(.14f,.045f,p.y);
        float inner=Ease(-.017f,-.086f,p.x);
        var pivot=V(-.078f,-.018f,-.064f);
        var turn=Quaternion.Euler(8*spread,36*spread,-5*spread);
        var arc=Quaternion.AngleAxis(54*spread,V(.62f,.72f,0));
        var link=V(.046f,-.104f,-.021f);
        var open=pivot+turn*(p-pivot)+(arc*link-link);
        var fold=V(.045f,-.023f,-.06f);
        var curled=fold+Quaternion.Euler(-24*spread,0,5*spread)*(p-fold)+V(.014f,0,.03f)*spread;
        return Vector3.Lerp(p,Vector3.Lerp(curled,open,inner),toes);
    }

    static void GesturePaw(Mesh baked,Transform foot,float spread){
        if(spread<=0){
            for(int k=-1;k<=1;k++){
                var bean=foot.Find("Bean "+k);
                bean.localPosition=V(.095f*k,-.119f,-.129f+.024f*Mathf.Abs(k));
                bean.localRotation=Quaternion.identity;
            }
            return;
        }
        var vertices=baked.vertices;
        var rest=new List<Vector4>();
        baked.GetUVs(0,rest);
        var origin=V(.267f,.129f,-.468f);
        for(int i=0;i<vertices.Length;i++){
            var p=(Vector3)rest[i]-origin;
            if(p.x<-.20f || p.x>.20f || p.y>.14f || p.z>-.035f)continue;
            vertices[i]+=foot.localRotation*(PointToe(p,spread)-p);
        }
        baked.vertices=vertices;
        baked.RecalculateNormals();
        baked.RecalculateBounds();
        for(int k=-1;k<=1;k++){
            var bean=foot.Find("Bean "+k);
            bean.localPosition=PointToe(V(.095f*k,-.119f,-.129f+.024f*Mathf.Abs(k)),spread);
            bean.localRotation=k==-1?Quaternion.Euler(8*spread,36*spread,-5*spread):Quaternion.Euler(-24*spread,0,5*spread);
        }
    }

    [MenuItem("Pepepet/Render Pirog desk reactions")]
    public static void DesktopReactions(){
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        EditorSceneManager.OpenScene(Scene);
        var orange=UnityEngine.Object.FindFirstObjectByType<Pirog>().gameObject;
        var player=orange.GetComponent<Animation>();
        var spine=orange.transform.Find("Spine");
        var green=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"PepeCat.prefab"));
        var source=green.GetComponent<Animation>();
        var rig=green.transform.Find("Root");
        var binding=rig.Cast<Transform>().Where(b=>b.name.StartsWith("Book") || b.name.StartsWith("Page")).ToArray();
        var props=new HashSet<string>(binding.Select(b=>b.name)){"Keys","Lid","Phone","Shades"};
        var head=spine.Find("Head");
        var mouth=new GingerSmile(head);
        var skins=new List<(SkinnedMeshRenderer skin,Mesh baked)>();
        foreach(var skin in UnityEngine.Object.FindObjectsByType<SkinnedMeshRenderer>(FindObjectsSortMode.None)){
            bool filter=skin.transform.IsChildOf(green.transform);
            skin.enabled=false;
            var baked=new Mesh{indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
            if(filter) {
                var mesh=UnityEngine.Object.Instantiate(skin.sharedMesh);
                var weights=mesh.boneWeights;
                var bones=skin.bones;
                var tri=mesh.triangles;
                var keep=new List<int>();
                for(int k=0;k<tri.Length;k+=3){
                    if(!props.Contains(bones[weights[tri[k]].boneIndex0].name))continue;
                    keep.Add(tri[k]);keep.Add(tri[k+1]);keep.Add(tri[k+2]);
                }
                if(keep.Count==0)continue;
                mesh.triangles=keep.ToArray();
                skin.sharedMesh=mesh;
            }
            skin.gameObject.AddComponent<MeshFilter>().sharedMesh=baked;
            skin.gameObject.AddComponent<MeshRenderer>().sharedMaterial=skin.sharedMaterial;
            skins.Add((skin,baked));
        }
        var cam=Camera.main;
        cam.backgroundColor=Color.clear;
        var rt=new RenderTexture(448,448,24,RenderTextureFormat.ARGB32){antiAliasing=4};
        cam.targetTexture=rt;
        var pic=new Texture2D(448,448,TextureFormat.RGBA32,false);
        Directory.CreateDirectory("Frames");
        foreach(string cmd in new[]{"Sniff","Typing","Call","Read","Shades","Beg"}){
            if(Environment.GetCommandLineArgs().Contains("-beg-only") && cmd!="Beg")continue;
            var clip=source.GetClip(cmd);
            bool type=cmd=="Typing",call=cmd=="Call";
            int count=Mathf.RoundToInt(25*clip.length);
            for(int i=0;i<count;i++){
                float t=(float)i/count;
                float a=2*Mathf.PI*t;
                float f=Ease(0,.19f,t)*Ease(1,.8f,t);
                float pick=Ease(.03f,.262f,t)*Ease(.98f,.775f,t);
                player.clip.SampleAnimation(orange,t*player.clip.length);
                clip.SampleAnimation(green,t*clip.length);
                float wear=Ease(.139f,.361f,t)*Ease(.931f,.774f,t);
                float adjust=Ease(.405f,.45f,t)*Ease(.537f,.48f,t);
                float point=Ease(.086f,.329f,t)*Ease(.953f,.73f,t);
                float spread=Ease(.18f,.337f,t)*Ease(.856f,.705f,t);
                float tap=Ease(.355f,.41f,t)*Ease(.506f,.43f,t)+Ease(.585f,.645f,t)*Ease(.746f,.67f,t);
                float page=Ease(.226f,.296f,t)*Ease(.443f,.339f,t)+Ease(.497f,.567f,t)*Ease(.72f,.61f,t);
                float sweep=Ease(.273f,.319f,t)*Ease(.399f,.342f,t)+Ease(.544f,.59f,t)*Ease(.67f,.613f,t);
                if(type){
                    var yaw=Quaternion.Euler(0,27,0);
                    var pivot=rig.Find("Keys").localPosition;
                    foreach(var n in new[]{"Keys","Lid"}){
                        var part=rig.Find(n);
                        part.localPosition=pivot+yaw*(part.localPosition-pivot)+V(-.14f,.01f,.251f);
                        part.localRotation=yaw*part.localRotation;
                    }
                    head.localRotation=Quaternion.Euler(-10-13*f,-12+f*(23+6*Mathf.Sin(a*2)),0);
                    head.localPosition+=V(0,.031f*f*Mathf.Sin(a*7),.053f*f);
                } else if(call){
                    var phone=rig.Find("Phone");
                    phone.localPosition+=V(-.075f,.30f*pick,-.12f);
                    head.localRotation=Quaternion.Euler(-9+5*pick*Mathf.Sin(a*4),-12,-10*pick);
                } else if(cmd=="Read"){
                    // Apply a single rigid adjustment to the whole binding, including
                    // every joint of each leaf. No change to the angle of the fan.
                    var pivot=rig.Find("BookSpine").localPosition;
                    var turn=Quaternion.Euler(0,10,0);
                    foreach(var part in binding){
                        part.localPosition=pivot+turn*(part.localPosition-pivot)+V(-.196f,.073f,.118f);
                        part.localRotation=turn*part.localRotation;
                    }
                    CheckBinding(rig,i);
                    head.localRotation=Quaternion.Euler(-10-f*(16+3*Mathf.Sin(5*a)),-12+f*(11+14*Mathf.Sin(3*a)),3*f*Mathf.Sin(2*a));
                    head.localPosition+=V(.048f*f*Mathf.Sin(3*a),.037f*f+.031f*page,.073f*f);
                } else if(cmd=="Shades"){
                    head.localRotation=Quaternion.Euler(-10+10*wear-7*adjust,-12-9*wear,7*wear);
                    var glasses=rig.Find("Shades");
                    glasses.position=head.TransformPoint(V(.18f*(1-wear),-.012f-.83f*(1-wear)+.043f*adjust,-.754f-.29f*(1-wear)));
                    glasses.rotation=head.rotation*Quaternion.Euler(-16*(1-wear),0,18*(1-wear)+4*adjust);
                } else if(cmd=="Beg"){
                    head.localRotation=Quaternion.Euler(-10+12*f+2*tap,-12-5*f,-5*f);
                    mouth.Shape(Ease(.13f,.31f,t)*Ease(.931f,.773f,t)*(.91f+.09f*tap));
                } else {
                    head.localPosition+=V(.125f*Mathf.Sin(a)*f,f*(-.214f+.044f*Mathf.Sin(a*7)),-.159f*f);
                    head.localRotation=Quaternion.Euler(-10-f*(7+4*Mathf.Sin(a*7)),-12+23*f*Mathf.Sin(a),0);
                }
                for(int j=0;j<2;j++){
                    var foot=spine.Find("Foot "+j);
                    var leg=spine.Find("Leg "+j);
                    if(type){
                        float reach=Ease(.02f,.144f,t)*Ease(.99f,.865f,t);
                        float beat=Ease(.235f,.30f,t)*Ease(.815f,.74f,t);
                        float keystroke=beat*(.5f+.5f*Mathf.Sin(11*a+(j==0?-1.52f:1.52f)));
                        foot.localPosition+=V((-.103f+.024f*Mathf.Sin(a*4))*reach,.187f*reach+.124f*keystroke+.114f*(reach-beat),(-.426f+.069f*(2*j-1))*reach);
                        leg.localPosition+=V(0,.097f*reach,-.158f*reach);
                    } else if(call && j==1){
                        foot.localPosition+=V(.57f*pick,.21f*f+.86f*pick,-.29f*pick);
                        foot.localRotation=Quaternion.Euler(66*pick,0,25*pick);
                        leg.localPosition+=V(.414f*pick,.26f*pick,-.32f*pick);
                    } else if(cmd=="Read" || (j==1 && (cmd=="Beg" || cmd=="Shades"))){
                        float lift=cmd=="Read"?f:cmd=="Beg"?point:
                            Ease(.033f,.15f,t)*Ease(.637f,.48f,t)+Ease(.645f,.766f,t)*Ease(.99f,.891f,t);
                        var board=rig.Find(j==0?"BookL":"BookR");
                        var grip=V((2*j-1)*(.63f+(.096f*page-.188f*sweep)*j),-.128f+.54f*page*j,-.174f+.17f*sweep*j);
                        var wrist=Quaternion.Euler(69-5*tap,10+3*tap,3-6*tap);
                        var tip=PointToe(V(-.095f,-.028f,-.217f),1);
                        var lips=spine.InverseTransformPoint(head.TransformPoint(V(.084f-.066f*tap,-.333f+.026f*tap,-.92f+.108f*tap)));
                        var target=cmd=="Read"?spine.InverseTransformPoint(board.TransformPoint(grip)):
                            cmd=="Beg"?lips-wrist*tip+V(.21f,-.075f,-.18f)*(1-lift):
                            V(.642f+.178f*wear,.424f+.952f*wear+.044f*adjust,-1.227f+.267f*wear);
                        var shoulder=spine.Find("Haunch "+j);
                        var bend=(shoulder.localPosition+target)*.5f+V((2*j-1)*.166f,-.174f,.039f);
                        leg.localPosition=Vector3.Lerp(leg.localPosition,bend,lift);
                        leg.localRotation=Quaternion.Slerp(leg.localRotation,Quaternion.FromToRotation(Vector3.down,target-bend),lift);
                        foot.localPosition=Vector3.Lerp(foot.localPosition,target,lift);
                        foot.localRotation=Quaternion.Euler(61*lift,0,-22*lift*(2*j-1));
                        if(cmd=="Beg"){
                            foot.localRotation=Quaternion.Slerp(Quaternion.identity,wrist,Ease(.09f,.316f,t)*Ease(.954f,.744f,t));
                        }
                    }
                }
                foreach(var pair in skins){
                    pair.skin.BakeMesh(pair.baked);
                    if(cmd=="Beg" && pair.skin.name=="BodyFur")
                        GesturePaw(pair.baked,spine.Find("Foot 1"),spread);
                }
                cam.Render();RenderTexture.active=rt;
                pic.ReadPixels(new Rect(0,0,448,448),0,0);pic.Apply();
                File.WriteAllBytes("Frames/"+cmd+i.ToString("D3")+".png",pic.EncodeToPNG());
            }
            Debug.Log("PIROG orange "+cmd+" "+count);
        }
        RenderTexture.active=null;cam.targetTexture=null;rt.Release();
        EditorSceneManager.OpenScene(Scene);
    }
}
