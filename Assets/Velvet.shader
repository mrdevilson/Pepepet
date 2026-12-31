Shader "Pirog/Velvet" {
 Properties {
   _Color ("Color", Color) = (1,1,1,1)
   _Kind ("Pattern", Float) = 0
 }
 SubShader {
 Pass {
   Cull Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #include "UnityCG.cginc"
   struct app { float4 vertex:POSITION; float3 normal:NORMAL; float4 uv:TEXCOORD0; };
   struct vf {float4 pos:SV_POSITION; float3 n:TEXCOORD0; float3 p:TEXCOORD1; float3 v:TEXCOORD2; float4 uv:TEXCOORD3;};
   vf vert(app a){
     vf o;
     o.pos=UnityObjectToClipPos(a.vertex);
     o.n=UnityObjectToWorldNormal(a.normal);
     o.p=a.vertex.xyz;
     o.uv=a.uv;
     o.v=WorldSpaceViewDir(a.vertex);
     return o;
   }
   float4 _Color;
   float _Kind;
   float edge(float d) {float w=max(0.003,fwidth(d)*0.64);return 1-smoothstep(-w,w,d);}
   half4 frag(vf i):SV_Target{
     float3 n=normalize(i.n), v=normalize(i.v), p=i.p;
     float mask=i.uv.w;
     if(_Kind==1)p=i.uv.xyz/float3(.857,.695,.686);
     if(_Kind==2){
        float3 q=i.uv.xyz-float3(0,.884,.049);
        p=float3(q.x/.52,(q.y*.993+q.z*.119)/.534,(q.z*.993-q.y*.119)/.882);
     }
     float x=abs(p.x),y=p.y,z=p.z;
     float3 c=_Color.rgb;
     bool pond=c.g>c.r && c.g>c.b;
     float3 stripe=pond ? float3(.105,.61,.365):float3(.74,.294,.112);
     float3 cream=pond ? float3(.878,1,.699):float3(1,.947,.829);
     if(_Kind>=10 && _Kind<=12){
        // Plain moss coat, pale throat and a few small gold flecks on the rump.
        float3 rest=i.uv.xyz;
        float3 light=float3(.782,.858,.422);
        if(_Kind==10){
            float throat=edge(rest.y+.399+.22*max(0.,rest.z+.38));
            c=lerp(c,light,.82*throat);
            float3 coral=lerp(float3(.738,.36,.224),float3(1,.699,.401),smoothstep(.35,.79,rest.y));
            c=lerp(c,coral,smoothstep(.14,.79,mask));
            float cheek=length(float2((abs(rest.x)-.654)*8,(rest.y+.143)*15));
            c=lerp(c,float3(.992,.655,.309),.55*(1-smoothstep(.2,1.,cheek))*step(rest.z,-.34));
        } else if(_Kind==11){
            c=lerp(c,light,.61*edge(rest.y-.28)*(1-mask));
            float2 q=rest.zy;
            float d=min(length(q-float2(.46,.64))-.071,length(q-float2(.65,.73))-.048);
            d=min(d,length(q-float2(.672,.58))-.032);
            c=lerp(c,float3(.855,.862,.311),edge(d));
        } else {
            c=lerp(c,float3(.224,.462,.133),smoothstep(.59,1.,mask));
        }
        float wrap=smoothstep(-.73,.94,dot(n,normalize(float3(-.45,.88,-.25))));
        float silhouette=smoothstep(.01,.23,saturate(dot(n,v)));
        c*=lerp(float3(.51,.58,.39),float3(1.11,1.08,.95),wrap);
        c+=saturate(n.y)*float3(.058,.044,.006);
        return float4(c*lerp(.57,1.,silhouette),1);
     }
     if(_Kind==13){
        // A heavy upper eyelid, horizontal pond-frog pupil and a single catchlight.
        float2 uv=p.xy;
        float ring=length(uv);
        float lid=y-(.214-.195*x*x+.057*p.x);
        float3 iris=lerp(float3(.89,.67,.237),float3(1,.984,.704),smoothstep(.06,.85,-y));
        float pupil=length((uv-float2(.017,-.104))*float2(1.77,2.11));
        iris=lerp(iris,float3(.07,.113,.076),edge(pupil-1));
        iris=lerp(iris,float3(.991,1,.874),edge(length((uv-float2(-.21,-.083))*float2(1,1.53))-.121));
        iris=lerp(iris,float3(.103,.182,.061),edge(.873-ring));
        iris=lerp(iris,float3(.285,.491,.127)+.16*y,edge(-lid));
        iris=lerp(iris,float3(.083,.181,.058),edge(abs(lid)-.069));
        return float4(iris,1);
     }
     if(_Kind==1){
       // Forehead, side stripes and a soft white blaze
       float bar=length(float2((x-.375-.038*y)/.084,(y-.93)/.535));
       float center=length(float2(x/.108,(y-.91)/.645));
       float side=length(float2((z+.03)/.49,(y-.04+.20*z)/.080));
       float side2=length(float2((z+.03)/.437,(y+.175+.22*z)/.072));
       c=lerp(c,stripe,edge(min(min(side,side2),min(bar,center))-1)*edge(y-1.09+.53*smoothstep(.38,.85,x)));
       float bib=-.52+.12*exp(-(x-.48)*(x-.48)*16)+.62*exp(-x*x*19);
       c=lerp(c,cream,edge(y-bib+2.55*max(0,z+.615)*max(0,z+.615)));
       float cheek=length(float2((x-.643)*6.5,(y+.271)*11));
       c=lerp(c,float3(1,.48,.37),.86*(pond ? 0 : 1)*(1-smoothstep(.5,1.13,cheek))*step(z,-.35));
       float3 inner=lerp(float3(.69,.204,.176),float3(1,.59,.53),smoothstep(.72,1.32,y));
       if(pond){
           inner=lerp(float3(.12,.48,.34),float3(.74,.95,.46),smoothstep(.70,1.35,y));
           float dots=length(float2(x*17,(y-.644)*13));
           c=lerp(c,cream,edge(dots-1)*step(z,0));
       }
       c=lerp(c,inner,smoothstep(.12,.8,mask));
     }
     if(_Kind==2){
       float d=abs(frac(1.65*z+.16*y+.5)-.5);
       c=lerp(c,stripe,edge(length(float2(d/.149,(y-1)/(.90-.124*cos(z*10))))-1));
       c=lerp(c,cream,edge(y+.59+min(z+.42,0)*2.4)*(1-smoothstep(.0,.75,mask)));
       float h=i.uv.y;
       float bands=abs(h-.585-.06*cos(z*7))-.035;
       c=lerp(c,stripe,.82*edge(min(bands,abs(h-.437-.045*cos(z*7))-.026))*smoothstep(.60,.95,x)*mask);
       c=lerp(c,cream,edge(h-.285-.027*cos(10*x)-.021*sin(z*12)));
     }
     if(_Kind==3){
        float t=i.uv.y;
        c=lerp(c,stripe,edge(abs(frac(t*4+.31)-.5)-.145));
        c=lerp(c,cream,edge(.80-t));
     }
     if(_Kind==4){
        c=lerp(float3(.11,.063,.102),float3(.55,.24,.09),smoothstep(.05,.94,-y));
        c=lerp(c,float3(.27,.19,.22),.55*smoothstep(.05,.92,y));
        float iris=length(float2(p.x*1.06,p.y+.02));
        c+=float3(.54,.285,.035)*smoothstep(.53,.74,iris)*edge(iris-.92)*smoothstep(.02,.82,-p.y);
        c=lerp(c,float3(.18,.079,.085),smoothstep(.85,1.,iris));
     }
     if(_Kind==5)return float4(c,1);
     if(_Kind==7){
        float row=abs(y+.445);
        float stitch=edge(abs(frac(atan2(p.x,-p.z)*28/6.283185+.5)-.5)-.286);
        c=lerp(c,float3(.026,.37,.37),.53*edge(abs(y+.67)-.06));
        c=lerp(c,float3(.64,1,.87),.82*edge(row-.048)*stitch);
     }
     if(_Kind==8){
        c=lerp(c,float3(.78,.338,.064),edge(abs(y-.066)-.04));
        c=lerp(c,float3(1,.917,.52),edge(abs(y-.15)-.045));
     }
     float l=dot(n,normalize(float3(-.52,.78,-.46)));
     float rim=pow(1-saturate(dot(n,v)),3);
     float3 col=c*lerp(float3(.69,.54,.57),float3(1.09,1.065,1.02),smoothstep(-.86,.84,l));
     col+=float3(.12,.057,.017)*max(0,-n.y)*saturate(c.r);
     col+=rim*(.07+.27*saturate(n.y+.36))*float3(1,.84,.62);
     if(_Kind==2)col*=.80+.2*smoothstep(.04,.26,i.uv.y);
     if(_Kind==4)col=c+rim*.09;
     return float4(col,1);
   }
   ENDCG
 }
 }
}
