"""Builds data/streets.geojson: street name lines (k=st, n=name, r=rank 1 main, 2 mid, 3 side street, 4 alley), highways (k=hw lines, k=hn labels, n like I-70), railroads (k=rl)
and river bridges (k=br, shapes).
Source: OpenStreetMap (ODbL, credit required), QuickOSM export of highway=* lines, trimmed to the fields used here."""
import json,re,collections,numpy as np,shapely,shapely.ops
from pyproj import Transformer
from shapely.geometry import shape,mapping
from shapely.ops import linemerge
t=Transformer.from_crs(4326,3735,always_xy=True).transform; b=Transformer.from_crs(3735,4326,always_xy=True).transform
tf=lambda g,t:shapely.transform(g,lambda a:np.column_stack(t(a[:,0],a[:,1])))
load=lambda p:json.load(open(p))['features']; ft=lambda f:tf(shape(f['geometry']),t)
hull=shapely.union_all([ft(f).buffer(0) for f in load('data/lots.geojson')]).convex_hull.buffer(250)
water=shapely.union_all([ft(f).buffer(0) for f in load('data/land.geojson') if f['properties']['k']=='water'])
RANK={'primary':1,'secondary':2,'tertiary':2,'unclassified':3,'residential':3,'living_street':3,'pedestrian':4,'service':4}
AB={'North':'N','South':'S','East':'E','West':'W'}; SF={'Street':'St','Avenue':'Ave','Boulevard':'Blvd','Drive':'Dr','Road':'Rd','Lane':'Ln','Place':'Pl','Court':'Ct','Alley':'Aly','Parkway':'Pkwy'}
def short(n):
    w=n.split()
    if len(w)>2 and w[0] in AB: w[0]=AB[w[0]]
    w=[{'3rd':'Third','4th':'Fourth','2nd':'Second','Martin':'M','Luther':'L','King':'King','Junior':'Jr'}.get(x,x) if 'Luther' in w or x[0].isdigit() else x for x in w]
    if w[-1] in SF: w[-1]=SF[w[-1]]
    return ' '.join(w)
L=collections.defaultdict(list); R={}; br=[]
for f in load('raw/osm_streets_2026-12-25.geojson'):
    p=f['properties']; h=p['highway']; g=ft(f)
    if p.get('bridge') and p.get('bridge')!='no' and h not in('service','pedestrian') and hull.buffer(400).intersects(g) and g.intersection(water).length>40:
        try: n=int(p.get('lanes',2))
        except ValueError: n=2
        br.append(g.buffer(max(12,n*6+4),cap_style=2))
    if h not in RANK or 'Connector' in p.get('name','') or not p.get('name') or p.get('tunnel'): continue
    n=short(p['name']); g=g.intersection(hull)
    if g.is_empty: continue
    L[n]+=[q for q in getattr(g,'geoms',[g]) if q.length>1]; R.setdefault(n,collections.Counter())[RANK[h]]+=g.length
BUMP={'E Gay St':2}   # tagged as a small street but a main downtown one
out=[]
for n,G in sorted(L.items()):
    c=R[n]; r=min(k for k,v in c.items() if v>=.25*sum(c.values()))
    r=BUMP.get(n,r)
    m=linemerge(G) if len(G)>1 else G[0]; keep=[]
    for q in sorted(getattr(m,'geoms',[m]),key=lambda q:-q.length):   # one line per street: drop the other side of divided roads and stubs
        if q.length<150 or any(q.intersection(k.buffer(90)).length>.7*q.length for k in keep): continue
        keep.append(q)
    for q in keep: out.append(({'k':'st','n':n,'r':r},q.simplify(4)))
# highways: every lane group is drawn, one side carries the label; they run past the lots so they leave the screen
hw=collections.defaultdict(list); far=hull.buffer(14000)
for f in load('raw/osm_streets_2026-12-25.geojson'):
    p=f['properties']
    if p['highway']!='motorway': continue
    g=ft(f).intersection(far); ref=' / '.join(x.strip().replace(' ','-',1) for x in p.get('ref','').split(';') if x.strip())
    if not g.is_empty: hw[ref]+=[q for q in getattr(g,'geoms',[g]) if q.length>1]
for n,G in sorted(hw.items()):
    m=linemerge(G) if len(G)>1 else G[0]; keep=[]
    for q in sorted(getattr(m,'geoms',[m]),key=lambda q:-q.length):
        out.append(({'k':'hw'},q.simplify(5)))
        if n and q.length>600 and not any(q.intersection(k.buffer(260)).length>.6*q.length for k in keep): keep.append(q); out.append(({'k':'hn','n':n},q.simplify(12)))
# railroads: active tracks (short tunnels are included so the lines join up; buildings hide them). Tracks within SIDE ft of a longer one are dropped, so a bundle reads as one line
def trim(L):   # owner request: no dead ends. Cut every loose end back to the nearest junction, unless the track runs well out of view
    out_=hull.buffer(2600); E=[]
    for q in L:   # cut tracks where another track's end touches them, then join by end points a couple of feet apart
        ends=[shapely.Point(o.coords[i]) for o in L if o is not q for i in (0,-1) if q.distance(shapely.Point(o.coords[i]))<3]
        d=sorted({round(q.project(e),1) for e in ends if 4<q.project(e)<q.length-4}); d=[0]+d+[q.length]
        E+=[shapely.ops.substring(q,a,b) for a,b in zip(d,d[1:]) if b-a>1]
    pts=[]
    def key(c):
        for i,k in enumerate(pts):
            if abs(k[0]-c[0])<4 and abs(k[1]-c[1])<4: return i
        pts.append(c); return len(pts)-1
    K=[(q,key(q.coords[0]),key(q.coords[-1])) for q in E]
    while True:
        c=collections.Counter(k for _,a,b in K for k in (a,b))
        keep=[(q,a,b) for q,a,b in K if not any(c[k]==1 and out_.contains(shapely.Point(pts[k])) for k in (a,b))]
        if len(keep)==len(K): return [q for q,_,_ in K]
        K=keep
SIDE=48; T=[ft(f).intersection(far) for f in load('raw/osm_rail_2026-12-25.geojson') if f['properties'].get('service') not in ('crossover','spur') and f['properties'].get('name')!='Mud Track']
T=[q for g in T if not g.is_empty for q in getattr(g,'geoms',[g]) if q.length>1]; T=trim(T); m=linemerge(T); keep=[]
for q in sorted(getattr(m,'geoms',[m]),key=lambda q:-q.length):
    if keep: q=q.difference(shapely.union_all(keep).buffer(SIDE))
    for e in getattr(q,'geoms',[q]):
        if e.length<220: continue
        if keep:   # reach back to the track it branches from
            u=shapely.union_all(keep); c=list(e.coords)
            for i in (0,-1):
                a=shapely.Point(c[i]); near_=shapely.ops.nearest_points(u,a)[0]
                if a.distance(near_)>SIDE+2: continue
                h=shapely.LineString(c); on=h.interpolate(140 if i==0 else h.length-140); d=np.array(a.coords[0])-np.array(on.coords[0]); d/=np.hypot(*d)
                far_=u.intersection(shapely.Point(np.array(a.coords[0])+d*170).buffer(60))   # join at a gentle angle, as a real switch does
                if far_.is_empty: continue
                j=shapely.ops.nearest_points(far_,shapely.Point(np.array(a.coords[0])+d*170))[0].coords[0]
                c.insert(0,j) if i==0 else c.append(j)
            e=shapely.LineString(c)
        keep.append(e)
rail=linemerge(trim(keep)); out+=[({'k':'rl'},q.simplify(4)) for q in getattr(rail,'geoms',[rail])]
print('rail miles',round(sum(q.length for q in T)/5280,1),'drawn',round(rail.length/5280,1))
if br: out+=[({'k':'br'},q.simplify(1)) for q in getattr(shapely.union_all(br),'geoms',[shapely.union_all(br)])]
json.dump({'type':'FeatureCollection','features':[{'type':'Feature','properties':p,'geometry':mapping(shapely.set_precision(tf(g,b),1e-6))} for p,g in out]},open('data/streets.geojson','w'),separators=(',',':'))
print(collections.Counter(p.get('r',p['k']) for p,_ in out),{p['n'] for p,_ in out if p['k']=='hn'}); print('main',sorted({p['n'] for p,_ in out if p.get('r')==1})); print('mid',sorted({p['n'] for p,_ in out if p.get('r')==2}))
