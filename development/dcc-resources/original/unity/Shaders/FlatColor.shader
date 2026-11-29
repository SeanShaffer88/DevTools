// Original MIT template; Built-in Render Pipeline only. Not URP/HDRP.
// https://docs.unity3d.com/6000.0/Documentation/Manual/SL-Shader.html
Shader "DevTools/FlatColor"
{
    Properties { _Color ("Color", Color) = (0.1, 0.5, 0.9, 1) }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            fixed4 _Color;
            struct VertexOutput { float4 position : SV_POSITION; };
            VertexOutput vert(float4 position : POSITION)
            {
                VertexOutput output;
                output.position = UnityObjectToClipPos(position);
                return output;
            }
            fixed4 frag(VertexOutput input) : SV_Target { return _Color; }
            ENDCG
        }
    }
}
