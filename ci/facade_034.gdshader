shader_type spatial;
render_mode cull_disabled;
uniform sampler2D wall : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wall_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color=vec3(.76,.71,.64);
uniform float plinth=0.;
varying vec3 world;
float h(vec2 p) {
    vec3 u=fract(vec3(p.xyx)*.1031);
    u+=dot(u,u.yzx+33.33);
    return fract((u.x+u.y)*u.z);
}
float n(vec2 p) {
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+1.),f.x),f.y);
}
void vertex() {world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
void fragment() {
    float base=world.y-plinth;
    float seep=n(vec2((world.x+world.z)*1.3,base*.18));
    float years=n(vec2((world.x-world.z)*.245,base*.39));
    float grime=(1.0-smoothstep(.42+seep*.32,3.8+seep*.73,base));
    vec3 wash=mix(vec3(.69,.66,.58),vec3(1.,1.,1.),smoothstep(.12,.79,years));
    vec3 tex=texture(wall,UV*.98).rgb;
    ALBEDO=tex*tint*wash*mix(vec3(1.0),vec3(.66,.64,.59),grime*.72);
    NORMAL_MAP=mix(vec3(.5,.5,1.), texture(wall_normal,UV*.98).rgb,.37);
    ROUGHNESS=.82+grime*.11;
    SPECULAR=.21;
}
