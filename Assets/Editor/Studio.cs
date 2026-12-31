using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.IO;
using System.Linq;
using System;

public partial class Kitten
{
    const string Scene="Assets/Studio.unity";
    [MenuItem("Pepepet/Rebuild model and studio")]
    public static void Generate()
    {
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        if(!AssetDatabase.IsValidFolder("Assets/Pirog"))AssetDatabase.CreateFolder("Assets","Pirog");
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        var cat=new Kitten();
        cat.Model();
        var anim=cat.root.gameObject.AddComponent<Animation>();
        anim.playAutomatically=false;
        anim.cullingType=AnimationCullingType.AlwaysAnimate;
        for(int i=0;i<Pirog.Moves.Length;i++){
            var c=cat.Bake(i);
            anim.AddClip(c,c.name);
            if(i==0)anim.clip=c;
        }
        cat.Pose(0,0);
        cat.root.gameObject.AddComponent<Pirog>();
        AssetDatabase.SaveAssets();
        PrefabUtility.SaveAsPrefabAssetAndConnect(cat.root.gameObject,Folder+"Pirog.prefab",InteractionMode.AutomatedAction);
        var cam=Node(null,"Studio Camera").gameObject.AddComponent<Camera>();
        cam.tag="MainCamera";
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color(.71f,.85f,.845f,0);
        cam.orthographic=true;
        cam.orthographicSize=1.89f;
        cam.transform.rotation=Quaternion.Euler(10,-24,0);
        cam.transform.position=V(.16f,1.44f,0)-cam.transform.forward*10;
        EditorSceneManager.SaveScene(scene,Scene);
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Scene,true)};
        if(Application.isBatchMode) Capture(!Environment.GetCommandLineArgs().Contains("-proof"));
    }

    public static void Frames()=>Capture(true);
    [MenuItem("Pepepet/Export macOS frames")]
    public static void Export(){
        if(EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())Frames();
    }

    public static void MintExport(){
        Pond();
        EditorSceneManager.OpenScene(Scene);
        UnityEngine.Object.DestroyImmediate(UnityEngine.Object.FindFirstObjectByType<Pirog>().gameObject);
        PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"Mint.prefab"));
        Capture(true,true,true);
    }

    [MenuItem("Pepepet/Render carrying loops")]
    public static void Carry(){
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        foreach(bool pond in new[]{false,true}){
            EditorSceneManager.OpenScene(Scene);
            if(pond && File.Exists(Folder+"PepeCat.prefab")){PepeHeld();continue;}
            if(pond){
                UnityEngine.Object.DestroyImmediate(UnityEngine.Object.FindFirstObjectByType<Pirog>().gameObject);
                PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"Mint.prefab"));
            }
            Capture(true,pond,true);
        }
    }

    static void Lift(Transform root,float t){
        var spine=root.Find("Spine");
        float sway=Mathf.Sin(t*2*Mathf.PI);
        foreach(string name in new[]{"Belly","Torso","Collar","Head"}){
            var joint=spine.Find(name);
            joint.localPosition+=V(.041f*sway,.146f,0);
        }
        for(int i=0;i<4;i++){
            var foot=spine.Find("Foot "+i);
            float swing=Mathf.Sin(t*2*Mathf.PI+i*1.7f);
            foot.localPosition+=V(-.039f*sway,.028f+.025f*swing,.06f*swing);
            foot.localRotation=Quaternion.Euler(-31+7*swing,0,5*sway);
            spine.Find("Haunch "+i).localPosition+=V(.04f*sway,.13f,0);
            spine.Find("Leg "+i).localPosition+=V(0,.045f,.026f*swing);
        }
    }

    static void Capture(bool all,bool pond=false,bool held=false)
    {
        if(!pond && !held)EditorSceneManager.OpenScene(Scene);
        var cat=UnityEngine.Object.FindFirstObjectByType<Pirog>();
        var anim=cat.GetComponent<Animation>();
        bool pepe=anim.GetClip("Held")!=null;
        var cam=Camera.main;
        if(pepe){
            cam.orthographicSize=1.876f;
            cam.transform.rotation=Quaternion.Euler(6,-44,0);
            cam.transform.position=V(.042f,1.372f,0)-cam.transform.forward*10;
        }
        cam.backgroundColor=Color.clear;
        var skins=cat.GetComponentsInChildren<SkinnedMeshRenderer>().Select(skin=>{
            var baked=new Mesh{indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
            skin.gameObject.AddComponent<MeshFilter>().sharedMesh=baked;
            skin.gameObject.AddComponent<MeshRenderer>().sharedMaterial=skin.sharedMaterial;
            skin.enabled=false;
            return (skin,baked);
        }).ToArray();
        int w=all?448:720;
        var rt=new RenderTexture(w,w,24,RenderTextureFormat.ARGB32){antiAliasing=4};
        cam.targetTexture=rt;
        var pic=new Texture2D(w,w,TextureFormat.RGBA32,false);
        string folder=all?"Frames/":"Build/Proof/";
        if(pond)folder+=pepe?"Mint/":"MintLegacy/";
        Directory.CreateDirectory(folder);
        void Render(string filename){
            foreach(var pair in skins)pair.skin.BakeMesh(pair.baked);
            cam.Render();
            RenderTexture.active=rt;
            pic.ReadPixels(new Rect(0,0,w,w),0,0);
            pic.Apply();
            File.WriteAllBytes(folder+filename+".png",pic.EncodeToPNG());
        }
        var joints=cat.GetComponentsInChildren<Transform>();
        var clips=pepe && !held ? Pirog.AllMoves : Pirog.Moves;
        for(int i=0;i<clips.Length;i++){
            var clip=anim.GetClip(pepe && held ? "Held":clips[i]);
            if(held && i>0)break;
            if(pepe && Environment.GetCommandLineArgs().Contains("-details") && i<32 && clip.name!="Beg")continue;
            int count=all?Mathf.RoundToInt((pepe?clip.frameRate:25)*clip.length):4;
            if(held && !pepe)count=40;
            bool blend=!(pepe && Pirog.Moving(clip.name)) && all && !held && i!=0 && Pirog.IsLoop(clip.name) && clip.name!="Held" && clip.name!="Climb";
            anim.clip.SampleAnimation(cat.gameObject,0);
            cat.transform.rotation=Quaternion.identity;
            var rest=joints.Select(j=>(j.localPosition,j.localRotation,j.localScale)).ToArray();
            for(int f=blend?-10:0;f<count;f++){
                float t=all?(float)Mathf.Max(f,0)/count:i==3?.34f:.5f;
                clip.SampleAnimation(cat.gameObject,t*clip.length);
                if(clip.name=="Read")CheckBinding(cat.transform.Find("Root"),f);
                if(held && !pepe)Lift(cat.transform,t);
                cat.transform.rotation=Quaternion.Euler(0,!all && f>0 ? 90*f : Pirog.Moving(clip.name)?(pepe?23:56):0,0);
                if(f<0){
                    float x=Mathf.SmoothStep(0,1,(10+f)/10f);
                    for(int k=0;k<joints.Length;k++){
                        Transform j=joints[k];
                        j.localPosition=Vector3.Lerp(rest[k].localPosition,j.localPosition,x);
                        j.localRotation=Quaternion.Slerp(rest[k].localRotation,j.localRotation,x);
                        j.localScale=Vector3.Lerp(rest[k].localScale,j.localScale,x);
                    }
                }
                Render((held?"Held":clip.name)+(f<0?"In"+(10+f).ToString("D3"):f.ToString("D3")));
            }
            Debug.Log("PIROG "+clip.name+" "+count);
        }
        if(pepe && all && !held && !Environment.GetCommandLineArgs().Contains("-details")){
            // Match joints by name to remove any dependence on hierarchy traversal order.
            using var rig=new BinaryReader(File.OpenRead("Build/MintRig.bin"));
            using var data=new BinaryReader(File.OpenRead("Build/GaitBlends.bin"));
            var bones=new Transform[rig.ReadInt32()];
            if(data.ReadInt32()!=bones.Length)throw new InvalidDataException();
            for(int j=0;j<bones.Length;j++){
                string bone=RigText(rig);
                bones[j]=joints.Single(t=>t.name==bone);
                rig.ReadInt32();RigPoint(rig);
            }
            cat.transform.rotation=Quaternion.identity;
            int sets=data.ReadInt32();
            for(int i=0;i<sets;i++){
                var prefix=RigText(data);
                int frames=data.ReadInt32();
                for(int f=0;f<frames;f++){
                    foreach(var joint in bones){
                        joint.localPosition=RigPoint(data);
                        joint.localRotation=new Quaternion(-data.ReadSingle(),-data.ReadSingle(),data.ReadSingle(),data.ReadSingle());
                        joint.localScale=V(data.ReadSingle(),data.ReadSingle(),data.ReadSingle());
                    }
                    Render(prefix+f.ToString("D3"));
                }
            }
            Debug.Log("PIROG gait transitions "+sets);
        }
        RenderTexture.active=null;
        cam.targetTexture=null;
        rt.Release();
        EditorSceneManager.OpenScene(Scene);
    }
}
