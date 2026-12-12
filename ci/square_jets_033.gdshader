shader_type spatial;
render_mode unshaded,cull_disabled,depth_draw_never,blend_mix,shadows_disabled;
void fragment() {
    float phase=fract(UV.x*5.7-TIME*1.95+UV.y*.197);
    float crest=smoothstep(.22,.47,phase)*(1.0-smoothstep(.70,1.0,phase));
    ALBEDO=mix(vec3(.48,.73,.81), vec3(.91,.97,.99),crest);
    ALPHA=.37+.41*crest;
}
