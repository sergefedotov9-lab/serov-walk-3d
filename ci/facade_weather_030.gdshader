shader_type spatial;
render_mode cull_disabled;
uniform sampler2D clean_surface : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D aging_surface : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D surface_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform vec4 wall_tint : source_color = vec4(0.82,0.78,0.69,1.0);
uniform float age_gain=1.0;
varying vec3 world_pos;
varying float building_height;
float hash_patch(vec2 a) {
    vec3 q=fract(vec3(a.xyx)*.1031);
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float noise_patch(vec2 a) {
    vec2 i=floor(a);
    vec2 u=fract(a);
    u=u*u*(3.0-2.0*u);
    return mix(mix(hash_patch(i),hash_patch(i+vec2(1,0)),u.x),mix(hash_patch(i+vec2(0,1)),hash_patch(i+vec2(1,1)),u.x),u.y);
}
void vertex() {
    world_pos=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
    building_height=VERTEX.y;
}
void fragment() {
    vec2 axis=vec2(.993,-.117);
    vec2 rel=world_pos.xz-vec2(2571.25,-245.02);
    float longitudinal=dot(rel,axis);
    float crosscheck=dot(rel,vec2(.117,.993));
    float side=step(6.0,crosscheck);
    float bay=floor(longitudinal/3.105);
    float col=fract(longitudinal/3.105);
    float level=floor(max(0.0,building_height-.62)/2.85);
    float floor_local=mod(max(0.0,building_height-.62),2.85);
    float f=hash_patch(vec2(bay,level+side*19.0));
    float fine=noise_patch(vec2(longitudinal*3.1,building_height*.48+side*6.0));
    float broad=noise_patch(vec2(longitudinal*.19,building_height*.34+side*3.2));

    // Sill runoff stops near the next seam; only some bays receive long stains.
    float fall=(1.0-smoothstep(.70,1.02,floor_local))*smoothstep(.06,.61,floor_local);
    float run_a=.21+.17*f;
    float run_b=.77-.16*f;
    float stream=(1.0-smoothstep(.010,.060,abs(col-run_a)))+(1.0-smoothstep(.014,.092,abs(col-run_b)));
    float pipe=1.0-smoothstep(.10,.59,abs(mod(longitudinal-5.0+12.0,24.0)-12.0));
    float roof_run=smoothstep(13.45,15.2,building_height)*smoothstep(.32,.89,fine);
    float splash=(1.0-smoothstep(.42,1.36,building_height))*(.36+.44*fine);
    float damp=(fall*stream*(.22+.43*f)+.20*pipe+.32*roof_run+.40*splash)*age_gain;
    float repaired=smoothstep(.83,.94,f)*smoothstep(.53,.73,broad)*.31;
    vec3 clean=texture(clean_surface,UV).rgb*wall_tint.rgb;
    vec3 worn=texture(aging_surface,UV*.79+vec2(f*.18,side*.37)).rgb*wall_tint.rgb;
    vec3 soot=mix(vec3(.44,.40,.34),vec3(.62,.54,.42),fine);
    ALBEDO=mix(mix(clean,worn,.19+repaired),worn*soot,clamp(damp,0.0,.62));
    NORMAL_MAP=texture(surface_normal,UV).rgb;
    NORMAL_MAP_DEPTH=.36*(1.0-smoothstep(24.0,115.0,length(VERTEX)));
    ROUGHNESS=mix(.81,.98,clamp(damp+broad*.1,0.0,1.0));
    SPECULAR=.15;
}
