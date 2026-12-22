"""Builds data/neighbors.json: for each piece, the pieces that touch it or sit within 25 ft (a narrow alley).
Pieces that overlap each other are never listed as neighbors, because combining them would count land twice."""
import json,warnings
warnings.filterwarnings('ignore')
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform
from shapely.strtree import STRtree
GAP=25
T=Transformer.from_crs(4326,3735,always_xy=True).transform
F=json.load(open('data/lots.geojson'))['features']
G=[transform(T,shape(f['geometry'])).buffer(0) for f in F]
t=STRtree(G); nb=[[] for _ in F]; over=[]
for i,g in enumerate(G):
    for j in t.query(g.buffer(GAP)):
        j=int(j)
        if j<=i or g.distance(G[j])>GAP: continue
        a=g.intersection(G[j]).area
        if a>50 and a>.02*min(g.area,G[j].area): over.append((i,j,a)); continue
        nb[i].append(j); nb[j].append(i)
json.dump({'nb':nb,'over':[[i,j] for i,j,a in over]},open('data/neighbors.json','w'),separators=(',',':'))
L=[len(x) for x in nb]
print('pieces',len(F),'with neighbors',sum(l>0 for l in L),'avg',round(sum(L)/len(L),1),'max',max(L))
print('overlapping pairs',len(over),[(F[i]['properties']['ADDRESS'],F[j]['properties']['ADDRESS'],round(a)) for i,j,a in sorted(over,key=lambda x:-x[2])[:6]])
print([(f['properties']['ADDRESS'],f['properties']['OWNER'],f['properties']['KEY']) for f in F if 'STATE AUTO' in f['properties']['OWNER']][:14])
