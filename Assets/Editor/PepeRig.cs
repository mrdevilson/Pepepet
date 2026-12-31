using System;
using System.Linq;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

// The GLB and this compact editor interchange stream are written from identical
// arrays by Model/animate.py. Convert handedness once at the import boundary.
public partial class Kitten
{
    static string RigText(BinaryReader reader) =>
        System.Text.Encoding.UTF8.GetString(reader.ReadBytes(reader.ReadInt32()));
    static Vector3 RigPoint(BinaryReader reader) =>
        V(reader.ReadSingle(),reader.ReadSingle(),-reader.ReadSingle());

    static void ImportFurMesh(BinaryReader r, Transform owner, Transform[] joints, Texture2D texture){
        int kind=r.ReadInt32(),count=r.ReadInt32(),indices=r.ReadInt32();
        var p=new Vector3[count];var n=new Vector3[count];var uv=new Vector2[count];
        var weights=new BoneWeight[count];
        for(int i=0;i<count;i++){
            p[i]=RigPoint(r); n[i]=RigPoint(r);
            uv[i]=new Vector2(r.ReadSingle(),1-r.ReadSingle());
            weights[i]=new BoneWeight{
                boneIndex0=(int)r.ReadSingle(),boneIndex1=(int)r.ReadSingle(),
                boneIndex2=(int)r.ReadSingle(),boneIndex3=(int)r.ReadSingle(),
                weight0=r.ReadSingle(),weight1=r.ReadSingle(),weight2=r.ReadSingle(),weight3=r.ReadSingle()};
        }
        var tris=new int[indices];
        for(int i=0;i<indices;i++)tris[i]=r.ReadInt32();
        var part=Node(owner,"Layer "+kind);
        var mesh=new Mesh{name="Pepe"+kind,indexFormat=IndexFormat.UInt32,
            vertices=p,normals=n,uv=uv,triangles=tris,boneWeights=weights,
            bindposes=joints.Select(t=>t.worldToLocalMatrix*owner.localToWorldMatrix).ToArray()};
        var renderer=part.gameObject.AddComponent<SkinnedMeshRenderer>();
        renderer.sharedMesh=Save(mesh,"Pepe/"+mesh.name+".asset");
        renderer.bones=joints;renderer.rootBone=joints[0];
        renderer.localBounds=new Bounds(Vector3.up,Vector3.one*6);
        renderer.quality=SkinQuality.Bone4;
        string[] colors={"141709","70a225","100e13","273b0a","ffffff","17110e","fffefa","ff9c7e","f16429","70a225","70a225","16c6ca","ffbc26","a361ef","ffffff","464167","a2b1dc","bb3738","ffefc2","183152","80bdd6","491321","fa6576"};
        ColorUtility.TryParseHtmlString("#"+colors[kind],out var color);
        var material=new Material(Shader.Find("Pirog/ShortFur")){color=color,name="Coat"+kind};
        material.SetFloat("_Kind",kind);
        material.SetInt("_Cull",kind==0?(int)CullMode.Front:(int)CullMode.Off);
        if(kind==9||kind==10)material.mainTexture=texture;
        if(kind==14)material.mainTexture=AssetDatabase.LoadAssetAtPath<Texture2D>(Folder+"Pepe/Concha.png");
        renderer.sharedMaterial=Save(material,"Pepe/"+material.name+".mat");
    }

    static void ImportMove(BinaryReader r,Animation player,Transform root,Transform[] joints){
        string name=RigText(r);
        int frames=r.ReadInt32();int rate=r.ReadInt32();
        bool loop=Pirog.IsLoop(name);
        var clip=new AnimationClip{legacy=true,name=name,frameRate=rate,wrapMode=loop?WrapMode.Loop:WrapMode.ClampForever};
        string[] channel={"localPosition.x","localPosition.y","localPosition.z","localRotation.x",
            "localRotation.y","localRotation.z","localRotation.w","localScale.x","localScale.y","localScale.z"};
        var samples=new float[frames,joints.Length,10];
        for(int f=0;f<frames;f++)for(int j=0;j<joints.Length;j++)for(int k=0;k<10;k++){
            float val=r.ReadSingle();
            samples[f,j,k]=(k>=2 && k<=4)?-val:val;
        }
        for(int j=0;j<joints.Length;j++){
            string path=AnimationUtility.CalculateTransformPath(joints[j],root);
            for(int k=0;k<10;k++){
                var values=new Keyframe[frames];
                for(int f=0;f<frames;f++)values[f]=new Keyframe((float)f/rate,samples[f,j,k]);
                if(values.All(v=>v.value==values[0].value)) values=new[]{values[0],values[frames-1]};
                var curve=new AnimationCurve(values);
                for(int f=0;f<curve.length;f++)curve.SmoothTangents(f,0);
                clip.SetCurve(path,typeof(Transform),channel[k],curve);
            }
        }
        clip.EnsureQuaternionContinuity();
        clip=Save(clip,"Pepe/"+name+".anim");
        player.AddClip(clip,name);
        if(name=="Idle")player.clip=clip;
    }

    [MenuItem("Pepepet/Import animated Pepe and export Mac frames")]
    public static void Pepe(){
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        if(!AssetDatabase.IsValidFolder(Folder+"Pepe"))AssetDatabase.CreateFolder("Assets/Pirog","Pepe");
        File.Copy("Build/Concha.png",Folder+"Pepe/Concha.png",true);
        AssetDatabase.ImportAsset(Folder+"Pepe/Concha.png",ImportAssetOptions.ForceSynchronousImport);
        string path=Folder+"Pepe/ShortCoat.png";
        File.Copy("Build/MintCoat.png",path,true);
        AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
        var importer=(TextureImporter)AssetImporter.GetAtPath(path);
        importer.textureCompression=TextureImporterCompression.Uncompressed;
        importer.wrapMode=TextureWrapMode.Repeat;importer.anisoLevel=4;importer.SaveAndReimport();
        var texture=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        EditorSceneManager.OpenScene(Scene);
        UnityEngine.Object.DestroyImmediate(UnityEngine.Object.FindFirstObjectByType<Pirog>().gameObject);
        var root=Node(null,"PepeCat");
        using var r=new BinaryReader(File.OpenRead("Build/MintRig.bin"));
        var joints=new Transform[r.ReadInt32()];
        for(int j=0;j<joints.Length;j++){
            var name=RigText(r);int parent=r.ReadInt32();
            joints[j]=Node(parent<0?root:joints[parent],name,RigPoint(r));
        }
        int meshes=r.ReadInt32();
        for(int i=0;i<meshes;i++)ImportFurMesh(r,root,joints,texture);
        var anim=root.gameObject.AddComponent<Animation>();
        anim.playAutomatically=false;
        anim.cullingType=AnimationCullingType.AlwaysAnimate;
        int moves=r.ReadInt32();
        for(int i=0;i<moves;i++)ImportMove(r,anim,root,joints);
        if(r.BaseStream.Position!=r.BaseStream.Length)throw new InvalidDataException();
        root.gameObject.AddComponent<Pirog>();
        AssetDatabase.SaveAssets();
        anim.clip.SampleAnimation(root.gameObject,0);
        PrefabUtility.SaveAsPrefabAssetAndConnect(root.gameObject,Folder+"PepeCat.prefab",InteractionMode.AutomatedAction);
        var camera=Camera.main;
        camera.orthographicSize=1.876f;
        camera.transform.rotation=Quaternion.Euler(6,-44,0);
        camera.transform.position=V(.042f,1.372f,0)-camera.transform.forward*10;
        EditorSceneManager.SaveScene(root.gameObject.scene,"Assets/PepeCat.unity");
        bool proof=Environment.GetCommandLineArgs().Contains("-proof");
        Capture(!proof,true);

    }
    // Validate the real sampled Unity transforms after handedness conversion
    // and any per-cat positioning. Positive local Z is inside the open book.
    static void CheckBinding(Transform rig,int frame){
        var spine=rig.Find("BookSpine");
        if(spine.localScale.x<.02f)return;
        var left=rig.Find("BookL");
        var right=rig.Find("BookR");
        foreach(var leaf in new[]{"PageA","PageB"}){
            if((rig.Find(leaf+"0").position-spine.position).sqrMagnitude>1e-8f)
                throw new InvalidDataException("Detached page at frame "+frame);
            for(int k=2;k<=8;k++){
                var p=rig.Find(leaf+k).TransformPoint(V(.594f*k/8,0,0));
                if(left.InverseTransformPoint(p).z<=0 || right.InverseTransformPoint(p).z<=0)
                    throw new InvalidDataException(leaf+" outside the book at frame "+frame);
            }
        }
    }

    static void PepeHeld(){
        EditorSceneManager.OpenScene(Scene);
        UnityEngine.Object.DestroyImmediate(UnityEngine.Object.FindFirstObjectByType<Pirog>().gameObject);
        PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"PepeCat.prefab"));
        Capture(true,true,true);
    }
}
