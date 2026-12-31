Shader "Pirog/ShortFur" {
 Properties {
   _MainTex ("Directional coat", 2D) = "white" {}
   _Color ("Base", Color) = (1,1,1,1)
   _Kind ("Surface",Float)=0
   [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float)=0
 }
 SubShader {
 Pass {
   Cull [_Cull]
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #include "UnityCG.cginc"
   struct data {float4 pos:SV_POSITION; float3 n:TEXCOORD0; float2 uv:TEXCOORD1;float3 p:TEXCOORD2;float depth:TEXCOORD3;};
   data vert(appdata_base a){
       data o;
       o.pos=UnityObjectToClipPos(a.vertex);
       o.n=UnityObjectToWorldNormal(a.normal);
       o.uv=a.texcoord.xy;
       o.p=a.vertex.xyz;
       o.depth=dot(mul((float3x3)unity_ObjectToWorld,a.vertex.xyz),UNITY_MATRIX_V[2].xyz);
       return o;
   }
   sampler2D _MainTex;
   float4 _Color;
   float _Kind;
   float4 frag(data i):SV_Target {
       float3 base=_Color.rgb;
       if(_Kind==0 || (_Kind>=2 && _Kind<=6)) return float4(base,1);
       float3 normal=normalize(i.n);
       float sky=smoothstep(-.91,.97,dot(normal,normalize(float3(-.4,.81,-.46))));
       float3 light=lerp(float3(.67,.70,.69),float3(1.06,1.063,1.03),sky);
       if(_Kind==14)base=tex2D(_MainTex,i.uv).rgb;
       if(_Kind==8)light=lerp(light,1,.36);
       if(_Kind==9 || _Kind==10) {
           // UVs move with the skin. Reduce contrast on the muzzle and at a distance.
           float strand=tex2D(_MainTex,i.uv).r/.843-1;
           float cheek=smoothstep(.69,1.13,-i.p.z)*smoothstep(.54,.84,i.p.y);
           base*=1+strand*lerp(1.14,.70,cheek);
           if(_Kind==10)base*=1.112;
           // Separate the shadow-side paws from the ones closest to the viewer.
           light*=1-.225*(1-smoothstep(.18,.73,i.p.y))*(1-smoothstep(-.74,.43,i.depth));
           light*=.86+.14*smoothstep(.0,.26,i.p.y);
           light*=1-.14*smoothstep(.26,.62,-i.p.z)*(1-smoothstep(.25,.52,i.p.y));
       }
       float rim=pow(1-saturate(dot(normal,UNITY_MATRIX_V[2].xyz)),3);
       return float4(base*light+float3(.133,.116,.031)*rim*sky,1);
   }
   ENDCG
 }
 }
}
