"""Fixes sections from lidar_buildings.py before merge_lidar.py, for county outlines that join an older building to one built after the 2022 flight.
Usage: python3 scripts/split_mixed.py <sections geojson>   (changed in place)
The older part keeps its LiDAR heights; the newer part gets the county height."""
import sys,json
from shapely.geometry import shape,mapping,Polygon
from shapely.ops import unary_union
F={f['properties']['OBJECTID']:(shape(f['geometry']).buffer(0),f['properties']['Roof_Height']) for f in json.load(open('raw/building_footprints_v1.geojson'))['features'] if f['properties']['OBJECTID'] in (2735,2848,2651)}
OLD={2735:Polygon([(1830400,714600),(1830643,714600),(1830643,714720),(1830626,714842),(1830400,714842)]),      # office at the west end; the garage beside it is new
     2848:Polygon([(1829795,715290),(1829815,715010),(1830100,715010),(1830100,715290)])}                      # two buildings on the east side; the one with the pool is new
d=json.load(open(sys.argv[1])); out=[f for f in d['features'] if f['properties']['id'] not in F]
def add(i,g,h):
    for q in getattr(g,'geoms',[g]):
        if q.geom_type=='Polygon' and q.area>40: out.append({'type':'Feature','properties':{'id':i,'h':round(h,1),'county':round(F[i][1],1),'n':0},'geometry':mapping(q)})
for i,old in OLD.items():
    g,h=F[i]; add(i,g.difference(old),h); rest=g.intersection(old); S=[(shape(f['geometry']).intersection(rest),f['properties']['h']) for f in d['features'] if f['properties']['id']==i]
    for q,k in S:
        if k>=12: add(i,q,k); rest=rest.difference(q.buffer(.01))
    add(i,rest.buffer(-1).buffer(1),12)          # low connecting pieces
add(2651,F[2651][0],33)                  # the one tall piece was a tree over the roof
json.dump({'type':'FeatureCollection','features':out},open(sys.argv[1],'w'))
