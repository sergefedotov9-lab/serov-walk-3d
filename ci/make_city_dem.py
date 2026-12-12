"""Generate a padded 30 m terrain grid in Serov's fixed game coordinates."""
import array,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
src,dst=map(Path,sys.argv[1:3])
sha='d17f2048fe98656d73db69ef8fd45d11602a557341d6298029cd986b90f53c00'
assert hashlib.sha256(src.read_bytes()).hexdigest()==sha
lat,lon=59.60554,60.57373
xscale,zscale=56463,111420
size=30; x0,z0,x1,z1=-8640,-7200,9120,5280
cols,rows=(x1-x0)//size+1,(z1-z0)//size+1
assert cols*rows<300000
with tempfile.TemporaryDirectory() as d:
    tref=Path(d)/'data.bin'
    extent=(lon+(x0-size/2)/xscale,lat-(z1+size/2)/zscale,lon+(x1+size/2)/xscale,lat-(z0-size/2)/zscale)
    subprocess.run(['gdalwarp','-q','-r','bilinear','-ot','Float32','-of','ENVI','-te',*map(str,extent),'-ts',str(cols),str(rows),str(src),str(tref)],check=True)
    heights=array.array('f',tref.read_bytes())
assert len(heights)==cols*rows and all(math.isfinite(h) and 40<h<400 for h in heights)
# Keep the already refined center profiles; feather rather than create a vertical seam.
if len(sys.argv)>3:
    old=json.loads(Path(sys.argv[3]).read_text())
    ox,oz=old['x_min'],old['z_min'];ow,oh=old['cols'],old['rows'];step=old['step_x']
    for j in range(rows):
        for i in range(cols):
            dx=x0+i*size-ox; dz=z0+j*size-oz
            edge=min(dx,dz,(ow-1)*step-dx,(oh-1)*step-dz)
            if edge<=0: continue
            assert dx%step==0 and dz%step==0
            k=j*cols+i
            w=min(1.,edge/150.);w=w*w*(3.-2*w)
            heights[k]=(1-w)*heights[k]+w*old['elevations'][int(dz//step)*ow+int(dx//step)]
source='Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. Resampled DSM, not ground survey; feathered to estimated legacy center.'
out={'format':'serov-dem-v1','origin_lat':lat,'origin_lon':lon,'x_min':x0,'z_min':z0,'step_x':size,'step_z':size,'cols':cols,'rows':rows,'source':source,'datum':150.0,'elevations':[round(h,2) for h in heights]}
dst.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
print(f'SEROV_DEM_OK {cols}x{rows}, {min(heights):.2f}..{max(heights):.2f} m, bounds {x0},{z0} to {x1},{z1}')
