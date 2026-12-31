using UnityEngine;

[RequireComponent(typeof(Animation))]
public class Pirog : MonoBehaviour
{
    public static readonly string[] Moves = {"Idle","Walk","Sit","Wave","Sleep","Stretch","Jump","Pet"};
    public static readonly float[] Seconds = {4, .8f, 3, 2, 5, 3, 1.2f, 2};
    public static bool Loop(int i) => i<=2 || i==4;
    public static readonly string[] AllMoves = {"Idle","Walk","Sit","Wave","Sleep","Stretch","Jump","Pet","Held","Lift","Squirm","Fall","Land","Run","Sneak","Pounce","Ball","Butterfly","Mouse","ChaseTail","Roll","Beg","Knead","Wash","Scratch","Shake","Sneeze","Startle","Sniff","Dance","Typing","Call","Reach","Climb","Mount","IdleListen","IdleDoze","IdleTail","IdlePaws","Read","Shades"};
    public static bool Moving(string name)=>name=="Walk" || name=="Run" || name=="Sneak";
    public static bool IsLoop(string name)=>Moving(name)||name=="Idle"||name=="Sleep"||name=="Sit"||name=="Held"||name=="Climb";
    static readonly int[] Rests={0,35,36,37,38};
    Animation player;
    int current,selection;
    float resume;
    int click;

    void Start()
    {
        player = GetComponent<Animation>();
        Play(0);
    }

    public void Play(int i)
    {
        selection=i;
        PlayClip(i);
    }

    void PlayClip(int i)
    {
        string name=AllMoves[i];
        var clip=player.GetClip(name);
        if(clip==null)return;
        current=i;
        player[name].time=0;
        player.CrossFade(name,.12f);
        bool vary=name.StartsWith("Idle") && player.GetClip("IdleListen")!=null;
        resume = !vary && IsLoop(name) ? float.PositiveInfinity : Time.time + clip.length-.06f;
    }

    // Skin culling bounds include the entire range of motion. Match the head and torso in local space.
    static bool HitsCat(Ray ray, Renderer part)
    {
        if (!(part is SkinnedMeshRenderer skin)) return part.bounds.IntersectRay(ray);
        if(skin.name=="Layer 9"){
            foreach(var b in skin.bones){
                float d=b.name=="Head"?1.4f:b.name=="Hip" || b.name=="Chest"?1.1f:.37f;
                if(new Bounds(b.position,Vector3.one*d).IntersectRay(ray))return true;
            }
            return false;
        }
        if (skin.name=="HeadFur" || skin.name=="BodyFur" || skin.name=="MintSkull" || skin.name=="MintCoat")
        {
            bool face = skin.name=="HeadFur" || skin.name=="MintSkull";
            Transform bone=skin.bones[0];
            var localRay=new Ray(bone.InverseTransformPoint(ray.origin),bone.InverseTransformVector(ray.direction));
            var size=face ? new Vector3(1.55f,1.26f,1.27f) : new Vector3(.93f,.97f,1.58f);
            if(new Bounds(Vector3.zero,size).IntersectRay(localRay)) return true;
        }
        foreach (var joint in skin.bones)
            if (new Bounds(joint.position, Vector3.one * .31f * joint.lossyScale.x).IntersectRay(ray))
                return true;
        return false;
    }

    void Update()
    {
        if(Time.time>=resume) {
            var name=AllMoves[current];
            if(name.StartsWith("Idle")){
                int prior=System.Array.IndexOf(Rests,current);
                PlayClip(Rests[(prior+Random.Range(1,Rests.Length))%Rests.Length]);
            } else PlayClip(name=="Lift"||name=="Squirm"?8:name=="Fall"?12:name=="Reach"?33:0);
        }
        if(player.GetClip("Run")!=null){
            if(Input.GetKeyDown(KeyCode.RightArrow))Play((selection+1)%AllMoves.Length);
            if(Input.GetKeyDown(KeyCode.LeftArrow))Play((selection+AllMoves.Length-1)%AllMoves.Length);
        }
        for(int i=0;i<Moves.Length;i++)
            if(Input.GetKeyDown((KeyCode)((int)KeyCode.Alpha1+i))) Play(i);
        if(Input.GetKeyDown(KeyCode.Alpha9) && player.GetClip("Held")!=null){
            Play(8);
        }
        if(Input.GetMouseButtonDown(0) && Camera.main != null)
        {
            var ray=Camera.main.ScreenPointToRay(Input.mousePosition);
            foreach(var r in GetComponentsInChildren<Renderer>())
                if(HitsCat(ray,r)) { Play(new[]{7,3,6,5}[click++%4]); break; }
        }
        if(Input.GetMouseButton(1)) transform.Rotate(0,-Input.GetAxis("Mouse X")*6,0, Space.World);
    }
}
