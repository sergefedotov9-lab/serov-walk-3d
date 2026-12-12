shader_type spatial;
render_mode cull_disabled;
void fragment() {
    vec2 p=UV-vec2(-11.25,13.04);
    float r=length(p);
    float a=atan(p.y,p.x);
    float w=sin(r*10.4-TIME*3.1+sin(a*9.0)*.46)*.6+
       sin(dot(p,vec2(8.42,3.29))+TIME*1.22)*.28+sin(dot(p,vec2(-3.16,11.38))-TIME*1.74)*.16;
    float jump=pow(.5+.5*sin(a*34.0),8.0);
    float foam=(1.0-smoothstep(.04,.31,abs(r-4.92)))*jump;
    foam+=.47*(1.0-smoothstep(.03,.24,abs(r-.84)));
    foam*=smoothstep(.30,.73,.5+.5*w);
    vec3 deep=mix(vec3(.035,.106,.113),vec3(.101,.187,.178),smoothstep(-.48,.81,w));
    vec3 reflection=mix(vec3(.12,.202,.232),vec3(.31,.43,.48),smoothstep(.0,1.0,1.0-abs(dot(normalize(NORMAL),normalize(VIEW)))));
    ALBEDO=mix(deep,reflection,.18)+foam*vec3(.25,.33,.32);
    ROUGHNESS=.23+foam*.36;
    SPECULAR=.5;
    NORMAL_MAP=vec3(.5+.135*cos(dot(p,vec2(8.42,3.29))+TIME*1.22),.5+.14*sin(r*10.4-TIME*3.1+a*.17),1.);
    NORMAL_MAP_DEPTH=.43;
}
