using UnityEngine;
using UnityEditor;
using System.Linq;
using System.Collections.Generic;
using static UnityEngine.Mathf;

public partial class Kitten
{
    static float Ease(float a,float b,float t)=>SmoothStep(0,1,InverseLerp(a,b,t));
    static float Pulse(float t,float start,float peak,float end)=>Ease(start,peak,t)*Ease(end,peak,t);

    void Pose(int move,float t)
    {
        float a=2*PI*t,s=Sin(a),breathe=Sin(a*(move==0?2:1));
        float walk=move==1?1:0;
        float sit=move==2?1:move==3?Ease(0,.17f,t)*Ease(1,.84f,t):0;
        float wave=move==3?Ease(.09f,.24f,t)*Ease(.92f,.76f,t):0;
        float nap=move==4?1:0;
        float stretch=move==5?Ease(.04f,.36f,t)*Ease(.94f,.66f,t):0;
        float jump=move==6?Clamp01(1-Pow((t-.49f)/.267f,2)):0;
        float crouch=move==6?Pulse(t,0,.185f,.30f)+Pulse(t,.68f,.795f,1):0;
        float pet=move==7?Ease(0,.17f,t)*Ease(1,.8f,t):0;
        float idle=move==0?1:0;
        float look=idle*(Pulse(t,.06f,.22f,.4f)-Pulse(t,.49f,.69f,.88f));
        float bob=.023f*breathe*(1-walk)+.048f*walk*Cos(2*a);
        float lower=.23f*crouch+.33f*nap;
        air.localPosition=V(0,.86f*jump);
        Vector3 hip=V(0,.837f+bob-.334f*sit-lower+.19f*stretch,.44f-.13f*sit);
        Vector3 chest=V(0,.931f+bob+.04f*sit-lower-.441f*stretch,-.342f+.23f*sit-.10f*stretch);
        body.localPosition=(hip+chest)/2;
        body.localRotation=Quaternion.LookRotation(hip-chest);
        body.localScale=V(1+.042f*crouch,1-.18f*nap,1+.12f*stretch);
        belly.localPosition=body.localPosition+V(0,.074f*sit,.049f*sit);
        belly.localRotation=Quaternion.Slerp(body.localRotation,Quaternion.identity,.77f*sit);
        belly.localScale=V(1,body.localScale.y,body.localScale.z-.19f*sit);
        neck.localPosition=chest+V(0,.065f,-.155f-.066f*sit);
        neck.localRotation=Quaternion.Euler(-9-7*sit+8*stretch,0,0);
        head.localPosition=chest+V(.062f*pet*Sin(2*a)+.05f*wave,
            .644f+.012f*breathe+.083f*sit-.488f*nap-.152f*pet-.112f*stretch,
            -.289f+.023f*sit-.256f*nap-.21f*stretch-.066f*pet);
        head.localRotation=Quaternion.Euler(-10+2*breathe-17*pet-14*jump+14*stretch+8*crouch+7*nap,
            -12+24*look-7*sit+12*nap,-6*look+12*pet*Sin(2*a)-11*wave+9*nap+3*walk*s);
        float shut=Max(nap,pet,stretch,wave,
            Pulse(t,.42f,.45f,.488f)*(idle+sit),Pulse(t,.81f,.845f,.88f)*idle);
        for(int k=0;k<2;k++){
            int side=2*k-1;
            float twitch=Pulse(t,.61f+k*.054f,.642f+k*.054f,.71f+k*.054f);
            ears[k].localRotation=Quaternion.Euler(10*jump+14*pet,-side*5*twitch,-side*(12*twitch+19*pet+10*nap+7*crouch));
            eyes[k].localScale=shut>.72f?Vector3.one*.001f:V(1,1-shut,1);
            lids[k].localScale=Vector3.one*(shut>.72f?1:.001f);
        }
        for(int i=0;i<4;i++){
            bool front=i<2;
            int side=2*(i%2)-1;
            float phase=a+i*PI+(front?0:PI*.61f);
            float stride=walk*Cos(phase);
            float lift=walk*Max(0,Sin(phase));
            float up=i==0?wave:0;
            var anchor=(front?chest:hip)+V(side*(front?.257f:.28f),-.046f);
            Vector3 foot=V(side*(.267f+(!front?.11f*sit:0)+.076f*nap),
                .129f+.156f*lift+jump*(front?.235f:.103f),
                (front?-.468f+.155f*sit-.593f*stretch-.636f*nap:.461f-.397f*sit+.121f*stretch-.217f*nap)
                 +.216f*stride+(front?-.29f:.261f)*jump);
            foot+=up*V(-.35f+.109f*Sin(a*4),.855f+.056f*Cos(a*4),-.645f);
            feet[i].localPosition=foot;
            feet[i].localRotation=Quaternion.Euler(90*up+12*lift+(front?31:-23)*jump,0,up*(26*Sin(4*a)-18));
            Vector3 knee=Vector3.Lerp(anchor,foot,.48f)+V(0,.014f,front?.063f+.09f*crouch:-.116f-.031f*sit-.06f*crouch);
            if(!front) knee.y=Max(.291f,knee.y);
            knee+=up*V(-.051f,-.204f,-.051f);
            knee.y=Max(knee.y,.207f);
            // Keep the upper socket seated in the chest while the lower leg follows the toes.
            thighs[i].localPosition=anchor;
            thighs[i].localRotation=Quaternion.Slerp(body.localRotation,
                Quaternion.FromToRotation(Vector3.down,(knee-anchor).normalized),.36f);
            shins[i].localPosition=knee;
            shins[i].localRotation=Quaternion.Slerp(Quaternion.FromToRotation(Vector3.down,
                (foot-anchor).normalized),feet[i].localRotation,.26f);
        }

        // Cubic tail path with a relaxed hook at the tip. Transport a ring along the tangent.
        Vector3 start=hip+V(0,0,.25f);
        Vector3 c1=start+V(.87f,-.066f-.32f*sit,.68f);
        Vector3 c2=V(1.68f+.14f*s,2.30f-.63f*sit,.55f+.15f*Cos(a));
        Vector3 end=V(.85f+.16f*s,1.814f+.125f*Cos(a)-.68f*sit,.477f+.20f*Cos(a));
        float rest=Max(nap,sit*.86f,pet*.31f);
        c1=Vector3.Lerp(c1,V(1.28f,.16f,1.28f),rest);
        c2=Vector3.Lerp(c2,V(1.54f,.176f,-.387f),rest);
        end=Vector3.Lerp(end,V(.78f+.062f*s,.153f,-.94f+.085f*Cos(a)),rest);
        for(int j=0;j<N;j++){
            float h=(float)j/(N-1);
            var d=Vector3.Lerp(Vector3.Lerp(start,c1,h),Vector3.Lerp(c1,c2,h),h);
            var e=Vector3.Lerp(Vector3.Lerp(c1,c2,h),Vector3.Lerp(c2,end,h),h);
            var tangent=(e-d).normalized;
            tail[j].localPosition=Vector3.Lerp(d,e,h);
            tail[j].localRotation=Quaternion.LookRotation(Vector3.Cross(V(.42f,-.57f,1),tangent),tangent);
        }
    }

    // Author editable legacy clips using local transforms and quaternion continuity.
    AnimationClip Bake(int move,bool mint=false)
    {
        float seconds=Pirog.Seconds[move];
        int count=RoundToInt(seconds*30);
        var clip=new AnimationClip{name=Pirog.Moves[move],legacy=true,frameRate=30,
            wrapMode=Pirog.Loop(move)?WrapMode.Loop:WrapMode.ClampForever};
        var joints=new[]{air,body,belly,head,neck}.Concat(ears).Concat(eyes).Concat(lids)
            .Concat(thighs).Concat(shins).Concat(feet).Concat(tail).ToArray();
        var keys=new Keyframe[joints.Length*10][];
        for(int k=0;k<keys.Length;k++)keys[k]=new Keyframe[count+1];
        for(int frame=0;frame<=count;frame++){
            if(mint)MintPose(move,(float)frame/count);
            else Pose(move,(float)frame/count);
            for(int j=0;j<joints.Length;j++){
                var p=joints[j].localPosition;
                var q=joints[j].localRotation;
                var scale=joints[j].localScale;
                for(int k=0;k<10;k++)
                    keys[j*10+k][frame]=new Keyframe(frame*seconds/count,k<3?p[k]:k<7?q[k-3]:scale[k-7]);
            }
        }
        for(int j=0;j<joints.Length;j++){
            var path=AnimationUtility.CalculateTransformPath(joints[j],root);
            for(int k=0;k<10;k++){
                string field=k<3?"localPosition."+"xyz"[k]:k<7?"localRotation."+"xyzw"[k-3]:"localScale."+"xyz"[k-7];
                var values=keys[j*10+k];
                if(values.All(v=>v.value==values[0].value))values=new[]{values[0],values[count]};
                var curve=new AnimationCurve(values);
                for(int l=0;l<curve.length;l++)curve.SmoothTangents(l,0);
                clip.SetCurve(path,typeof(Transform),field,curve);
            }
        }
        clip.EnsureQuaternionContinuity();
        return Save(clip,(mint?"MintClips/":"")+clip.name+".anim");
    }
}
