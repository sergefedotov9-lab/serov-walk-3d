shader_type spatial;
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint:source_color=vec3(.89,.873,.82);
varying vec3 local_p;
varying vec3 local_n;
void vertex() {
    local_p=VERTEX;
    local_n=NORMAL;
}
void fragment() {
    vec3 n=abs(normalize(local_n));
    n=pow(n,vec3(3.0));
    n/=max(n.x+n.y+n.z,.001);
    vec3 t=texture(plaster,local_p.zy*.45).rgb*n.x+
           texture(plaster,local_p.xz*.45).rgb*n.y+
           texture(plaster,local_p.xy*.45).rgb*n.z;
    float base=1.0-(1.0-smoothstep(.45,3.80,local_p.y))*.21;
    float dust=sin(local_p.x*1.23+local_p.z*.61)*sin(local_p.y*.62+1.1)*.025;
    ALBEDO=t*tint*(base+dust);
    ROUGHNESS=.86;
    SPECULAR=.24;
}
