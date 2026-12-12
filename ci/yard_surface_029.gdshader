shader_type spatial;
render_mode cull_disabled;
uniform sampler2D clean_color: source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D cracked_color: source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D cracked_normal: hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D cracked_roughness: repeat_enable, filter_linear_mipmap;
varying vec2 world_xz;
float stamp(vec2 a) {
    vec3 p=fract(vec3(a.xyx)*.1031);
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}
float blend_noise(vec2 p) {
    vec2 i=floor(p);
    vec2 f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(stamp(i),stamp(i+vec2(1,0)),f.x),mix(stamp(i+vec2(0,1)),stamp(i+vec2(1,1)),f.x),f.y);
}
void vertex() { world_xz=(MODEL_MATRIX*vec4(VERTEX,1.0)).xz; }
void fragment() {
    float macro=blend_noise(world_xz*.18);
    float wear=.10+.74*smoothstep(.40,.79,macro);
    vec2 da=world_xz/1.82;
    vec3 base=texture(clean_color,world_xz/3.2).rgb;
    vec3 broken=texture(cracked_color,da).rgb;
    ALBEDO=mix(base,broken*vec3(1.03,1.00,.92),wear)*(0.91+.13*macro);
    NORMAL_MAP=texture(cracked_normal,da).rgb;
    NORMAL_MAP_DEPTH=wear*.37*(1.0-smoothstep(20.0,95.0,length(VERTEX)));
    ROUGHNESS=mix(.85,max(.63,texture(cracked_roughness,da).r),wear);
    SPECULAR=.20;
}
