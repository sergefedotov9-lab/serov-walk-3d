shader_type spatial;
render_mode cull_disabled,shadows_disabled;
varying float variant;
void vertex(){
    variant=INSTANCE_CUSTOM.r;
    vec3 origin=MODEL_MATRIX[3].xyz;
    float f=clamp(UV.y,0.,1.);
    float t=TIME*1.33+dot(origin.xz,vec2(.391,.304))+variant*.45;
    VERTEX.x+=(sin(t)*.036+sin(t*1.12+1.3)*.016)*f*f;
    VERTEX.z+=.019*cos(t*.81)*f*f;
}
void fragment(){
    vec3 base=mix(vec3(.063,.082,.026),vec3(.224,.244,.09),variant);
    float shade=mix(.70,1.18,smoothstep(.0,1.,UV.y));
    ALBEDO=base*shade;
    ROUGHNESS=.92;
    SPECULAR=.09;
}
