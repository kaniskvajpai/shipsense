"""Clip Natural Earth public-domain land polygons to the Yantai region.
Usage: python src/build_regional_basemap.py /path/to/ne_10m_land.geojson
Input: https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_10m_land.geojson
"""
import hashlib,json,sys
from pathlib import Path
B=(118.35,36.25,123.15,38.35)
def clip(poly,axis,limit,keep_greater):
    if not poly:return []
    out=[]
    inside=lambda p:p[axis]>=limit if keep_greater else p[axis]<=limit
    a=poly[-1];ai=inside(a)
    for b in poly:
        bi=inside(b)
        if ai!=bi:
            t=(limit-a[axis])/(b[axis]-a[axis])
            out.append([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])])
        if bi:out.append(b)
        a,ai=b,bi
    return out
def crop(ring):
    if not ring:return []
    if max(x[0] for x in ring)<B[0] or min(x[0] for x in ring)>B[2] or max(x[1] for x in ring)<B[1] or min(x[1] for x in ring)>B[3]:return []
    for axis,limit,g in [(0,B[0],True),(0,B[2],False),(1,B[1],True),(1,B[3],False)]:ring=clip(ring,axis,limit,g)
    out=[]
    for p in ring:
        p=[round(p[0],5),round(p[1],5)]
        if not out or p!=out[-1]:out.append(p)
    return out if len(out)>=3 else []
path=Path(sys.argv[1]); raw=path.read_bytes(); world=json.loads(raw)
polys=[]
for feature in world['features']:
    g=feature['geometry']
    for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates'] if g['type']=='MultiPolygon' else []):
        rings=[crop(r) for r in poly]
        if rings and rings[0]:polys.append([r for r in rings if r])
result={'source':'Natural Earth 1:10m land, public domain','url':'https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-land/','source_sha256':hashlib.sha256(raw).hexdigest(),'bounds':B,'polygons':polys}
p=Path(__file__).resolve().parents[1]/'web/src/geo/yantai-land.json';p.write_text(json.dumps(result,separators=(',',':')));print(len(polys),'polygons',p.stat().st_size,result['source_sha256'])
