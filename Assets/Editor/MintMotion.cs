using UnityEngine;
using static UnityEngine.Mathf;

public partial class Kitten
{
    void MintPose(int move,float t)
    {
        float a=t*2*PI,s=Sin(a),breath=Sin(2*a);
        float walk=move==1?1:0,sleep=move==4?1:0;
        float sit=move==2?1:move==3?Ease(0,.24f,t)*Ease(1,.76f,t):0;
        float wave=move==3?Ease(.12f,.29f,t)*Ease(.85f,.69f,t):0;
        float stretch=move==5?Ease(.03f,.31f,t)*Ease(.97f,.65f,t):0;
        float leap=move==6?Clamp01(1-Pow((t-.49f)/.267f,2)):0;
        float preload=move==6?Pulse(t,0,.19f,.31f)+Pulse(t,.68f,.79f,1):0;
        float pet=move==7?Ease(0,.16f,t)*Ease(1,.85f,t):0;
        float look=move==0?Pulse(t,.02f,.217f,.43f)-.75f*Pulse(t,.47f,.726f,.97f):0;
        float rise=walk*(.205f+.036f*Cos(2*a))+.124f*leap;
        float nod=.017f*breath*(1-walk);
        // Resting pose is a low crouch. The front paws stay planted as the shoulders lift.
        air.localPosition=V(-.017f,leap*.967f,-.004f);
        air.localRotation=Quaternion.Euler(0,17*(1-walk)-6*sit+2*walk*s,0);
        body.localPosition=V(.048f*walk*s,.61f+rise+.094f*sit+nod+.097f*stretch,.258f-.12f*sit);
        body.localRotation=Quaternion.Euler(23*sit-19*stretch-7*leap,0,0);
        body.localScale=V(1+.047f*preload,1-.1f*sleep-.057f*preload,.99f-.165f*sit);
        belly.localPosition=V(0,.61f+rise,.258f-.15f*sit);
        belly.localRotation=Quaternion.Euler(sit*6-stretch*4,0,0);
        belly.localScale=V(1,1-.08f*sleep,1-.18f*sit);
        neck.localPosition=V(0,.72f,-.5f);
        head.localPosition=V(.068f*pet*Sin(2*a)+.038f*wave,
            .983f+rise+.387f*sit-.298f*sleep-.212f*stretch-.14f*pet-.178f*preload+nod,
            -.741f+.294f*sit-.209f*sleep-.243f*stretch-.072f*pet);
        head.localRotation=Quaternion.Euler(-12+breath*1.5f-13*pet-14*leap+9*preload+3*sleep,
            -18+look*18+8*walk+9*sleep,-4*look-9*wave+11*pet*Sin(2*a)+7*sleep+2.5f*walk*s);
        float blink=Max(sleep,pet,stretch,move==0||move==2?Pulse(t,.304f,.356f,.412f):0);
        for(int k=0;k<2;k++){
            int sign=k*2-1;
            float flick=Pulse(t,.56f+k*.065f,.607f+k*.065f,.704f+k*.065f);
            ears[k].localRotation=Quaternion.Euler(9*leap+15*pet,-sign*11*flick,-sign*(14*flick+17*pet+11*sleep));
            float shut=Max(blink,k==0?wave:0);
            eyes[k].localScale=shut>.82f?Vector3.one*.001f:V(1,1-shut,1);
            lids[k].localScale=Vector3.one*(shut>.82f?1:.001f);
        }
        for(int i=0;i<4;i++){
            bool front=i<2;
            int side=i%2*2-1;
            float phase=a+i*PI+(front?0:.63f*PI);
            float push=walk*Cos(phase);
            float lift=walk*Max(0,Sin(phase));
            float up=i==0?wave:0;
            Vector3 start=V(side*(front?.435f:.478f),front?.56f:.509f,front?-.481f:.681f);
            var shoulder=start+V(.04f*s*walk,rise+(front?.29f:-.051f)*sit+(front?-.10f:.225f)*stretch,
                                  (front?.105f:-.156f)*sit);
            Vector3 paw=V(side*((front?.405f:.474f)+(front?-.052f:.052f)*sit),.131f+.164f*lift,
                (front?-.966f+.391f*sit-.30f*stretch-.186f*sleep+.143f*walk:.453f-.312f*sit+.122f*stretch)+.194f*push);
            paw+=V(-.341f+.095f*Sin(3*a),.797f+.075f*Cos(3*a),-.499f)*up;
            paw+=V(0,front?.21f:.085f,front?-.226f:.21f)*leap;
            feet[i].localPosition=paw;
            feet[i].localRotation=Quaternion.Euler(96*up+14*lift+(front?32:-21)*leap,0,up*(21*Sin(a*3)-16));
            var knee=Vector3.Lerp(shoulder,paw,.51f)+V(0,-.135f*up,front?.07f:-.073f);
            thighs[i].localPosition=shoulder;
            thighs[i].localRotation=Quaternion.Euler((front?18:-9)*sit+up*19,0,0);
            shins[i].localPosition=knee;
            shins[i].localRotation=Quaternion.Euler(35*up+(front?21:-15)*leap+19*lift,0,0);
        }
        // The tail stands up behind the rump, then curls away from the back.
        Vector3 basePoint=V(.14f,.664f+rise+.13f*stretch,.893f-.206f*sit);
        Vector3 mid=V(.618f+.07f*s,1.04f+.14f*walk,1.37f-.234f*sit);
        Vector3 end=V(.71f+.116f*s,1.88f+.082f*Cos(a)+.128f*walk,1.18f-.15f*sit);
        Vector3 tip=V(.352f+.119f*s,1.67f+.099f*Cos(a)+.12f*walk,1.07f-.11f*sit);
        float relax=Max(sleep,.69f*stretch,.34f*pet);
        Vector3 position=basePoint;
        for(int j=0;j<N;j++){
            float u=(float)j/(N-1);
            var high=u<.5f ?
                Cubic(basePoint,basePoint+V(.307f,.012f,.491f),mid-V(0,.304f,0),mid,u*2) :
                Cubic(mid,mid+V(0,.364f,0),end,tip,u*2-1);
            var low=Cubic(basePoint,V(1.54f,.1f,1.43f),V(1.391f,.1f,-.55f),V(.794f+.08f*s,.135f,-.97f),u);
            var next=Vector3.Lerp(high,low,relax);
            tail[j].localPosition=next;
            if(j>0){
                var tangent=(next-position).normalized;
                tail[j-1].localRotation=Quaternion.LookRotation(Vector3.Cross(V(.12f,-.46f,1),tangent),tangent);
            }
            position=next;
        }
        tail[N-1].localRotation=tail[N-2].localRotation;
    }
    static Vector3 Cubic(Vector3 a,Vector3 b,Vector3 c,Vector3 d,float t)
    {
        float u=1-t;
        return a*(u*u*u)+3*b*(u*u*t)+3*c*(u*t*t)+d*(t*t*t);
    }
}
