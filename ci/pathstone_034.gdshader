shader_type spatial;
render_mode cull_disabled;
uniform sampler2D stone : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bump : hint_normal, filter_linear_mipmap, repeat_enable;
varying vec2 world;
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
void vertex() { world=(MODEL_MATRIX*vec4(VERTEX,1.)).xz; }
void fragment() {
    vec2 q=mat2(vec2(.996,.086),vec2(-.086,.996))*world;
    vec2 tile=q/vec2(.302,.152);
    tile.x+=.5*mod(floor(tile.y),2.0);
    vec2 cell=floor(tile);
    vec2 f=fract(tile);
    vec2 edge=min(f,1.-f)*vec2(.302,.152);
    float d=min(edge.x,edge.y);
    float aa=max(.0014,fwidth(d)*.78);
    float seam=1.-smoothstep(.004-aa,.009+aa,d);
    float variance=h(cell);
    float patch=n(world*.46)*.51+n(world*.105)*.49;
    vec3 sand=texture(stone,q*.89+vec2(.37,.02)).rgb;
    float grit=n(world*28.0);
    vec3 block=mix(vec3(.304,.263,.220),vec3(.389,.365,.327),variance);
    block*=.78+patch*.33+grit*.16;
    block=mix(block,sand*.64,.21);
    vec3 grout=mix(vec3(.15,.128,.108),vec3(.174,.170,.130),patch);
    float visible=1.0-smoothstep(.018,.075,max(fwidth(q.x),fwidth(q.y)));
    ALBEDO=mix(block,grout,seam*visible*.83+.10*(1.0-visible));
    vec3 detail=texture(bump,q*.59).rgb;
    NORMAL_MAP=mix(vec3(.5,.5,1.0),detail,.17*visible);
    NORMAL_MAP_DEPTH=.5;
    ROUGHNESS=mix(.85,.96,patch);
    SPECULAR=.14;
}
