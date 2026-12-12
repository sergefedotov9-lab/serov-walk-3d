shader_type spatial;
render_mode cull_disabled;
uniform sampler2D grass_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_bump : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D soil_bump : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D landcover : filter_linear, repeat_disable;
varying vec2 world_xz;

float hill_hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float patch_noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f*f*(3.0-2.0*f);
    return mix(mix(hill_hash(i),hill_hash(i+vec2(1.0,0.0)),f.x),
           mix(hill_hash(i+vec2(0.0,1.0)),hill_hash(i+vec2(1.0,1.0)),f.x),f.y);
}
void vertex() {
    world_xz = (MODEL_MATRIX * vec4(VERTEX,1.0)).xz;
}
void fragment() {
    vec2 uv = world_xz/3.5;
    vec2 uv2 = mat2(vec2(0.80,0.60),vec2(-0.60,0.80)) * (world_xz/6.8)+vec2(0.37,0.82);
    vec2 mask_uv = clamp((world_xz-vec2(-8640.0,-7200.0))/vec2(17760.0,12480.0),vec2(0.0),vec2(1.0));
    vec2 cover = texture(landcover,mask_uv).rg;
    float fine = patch_noise(world_xz*0.115);
    float broad = patch_noise(world_xz*0.021+vec2(2.4,-5.7));
    float wear = clamp(cover.r*0.68 + smoothstep(0.58,0.80,fine)*0.27 + broad*0.12 - cover.g*0.12,0.03,0.62);
    vec3 a = texture(grass_color,uv).rgb;
    vec3 b = texture(grass_color,uv2).rgb;
    vec3 g = mix(a,b,0.30+0.38*fine) * mix(vec3(0.80,0.86,0.77),vec3(1.06,1.00,0.84),broad);
    vec3 s = texture(soil_color,uv2).rgb * vec3(0.88,0.90,0.84);
    ALBEDO = mix(g,s,wear);
    NORMAL_MAP = mix(texture(grass_bump,uv).rgb,texture(soil_bump,uv2).rgb,wear);
    NORMAL_MAP_DEPTH = 0.34*(1.0-smoothstep(35.0,155.0,length(VERTEX)));
    ROUGHNESS = mix(0.91,0.96,wear);
    SPECULAR = 0.18;
}
