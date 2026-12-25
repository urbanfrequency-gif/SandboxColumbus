"""Puts the LiDAR sections from lidar_buildings.py on the map: swaps each matching footprint in data/buildings.geojson for its sections.
Usage: python3 scripts/merge_lidar.py <sections geojson>
Run once on simple footprints. Buildings are matched by location; `on` tags (building stands on a lot) are copied to every section."""
import sys,json,collections
from pyproj import Transformer
from shapely import set_precision,STRtree
from shapely.geometry import shape,mapping
from shapely.ops import transform,unary_union
T=Transformer.from_crs(3735,4326,always_xy=True).transform; W='data/buildings.geojson'
web=json.load(open(W)); F=web['features']; ws=[shape(f['geometry']).buffer(0) for f in F]; tree=STRtree(ws)
sec=collections.defaultdict(list)
for f in json.load(open(sys.argv[1]))['features']: sec[f['properties']['id']].append((transform(T,shape(f['geometry'])).buffer(0),f['properties']['h']))
drop,new,miss=set(),[],[]
for i,S in sec.items():
    u=unary_union([g for g,_ in S]); best=max(((ws[k].intersection(u).area/ws[k].union(u).area,k) for k in tree.query(u)),default=(0,0))
    if best[0]<.7: miss.append((i,round(best[0],2),[round(c,5) for c in u.centroid.coords[0]])); continue
    k=int(best[1]); assert k not in drop; drop.add(k); on=F[k]['properties'].get('on')
    for g,h in S:
        g=set_precision(g,1e-6)
        for q in getattr(g,'geoms',[g]):
            if q.geom_type!='Polygon' or q.area<3e-10: continue
            p={'h':round(h*.3048,1)}
            if on: p['on']=on
            m=mapping(q); new.append({'type':'Feature','properties':p,'geometry':{'type':'Polygon','coordinates':[[[round(a,6),round(b,6)] for a,b in r] for r in m['coordinates']]}})
web['features']=[f for k,f in enumerate(F) if k not in drop]+new
json.dump(web,open(W,'w'),separators=(',',':'))
print('replaced',len(drop),'buildings with',len(new),'sections; no match on the map:',miss)
