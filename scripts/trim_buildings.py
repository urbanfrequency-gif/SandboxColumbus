"""Drops 3D buildings outside the area the lots cover: the outline drawn around all lots, plus MARGIN ft. A building stays if its middle is inside.
Usage: python3 scripts/trim_buildings.py   (run on the simple footprints, before merge_lidar.py)"""
import json,numpy as np,shapely
from pyproj import Transformer
from shapely.geometry import shape
MARGIN=200
t=Transformer.from_crs(4326,3735,always_xy=True).transform
ft=lambda f:shapely.transform(shape(f['geometry']).buffer(0),lambda a:np.column_stack(t(a[:,0],a[:,1])))
W='data/buildings.geojson'; b=json.load(open(W)); n=len(b['features'])
area=shapely.union_all([ft(f) for f in json.load(open('data/lots.geojson'))['features']]).convex_hull.buffer(MARGIN)
b['features']=[f for f in b['features'] if area.contains(ft(f).centroid)]
json.dump(b,open(W,'w'),separators=(',',':')); print('buildings kept',len(b['features']),'of',n)
