shader_type spatial;
render_mode cull_disabled;
void fragment() {
    vec2 p=UV-vec2(-11.25,13.04);
    float r=length(p);
    float w=sin(r*9.1-TIME*3.1)+sin((p.x+p.y*.63)*7.0+TIME*2.8)*.58;
    ALBEDO=mix(vec3(.07,.20,.23),vec3(.21,.36,.38),smoothstep(-1.15,1.65,w));
    ROUGHNESS=.23;
    SPECULAR=.53;
    NORMAL_MAP=vec3(.5+.18*sin(p.x*7.0+TIME*1.4),.5+.15*cos(p.y*6.4+TIME*1.5),1.0);
    NORMAL_MAP_DEPTH=.32;
}
