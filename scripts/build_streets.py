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
# plain road shapes, by width in ft (k=rd, w): named public roads only, no parking aisles, driveways or alleys. They run past the lots so they leave the screen
near=hull.buffer(5200); rd=collections.defaultdict(list)
for f in load('raw/osm_streets_2026-12-25.geojson'):
    p=f['properties']; h=p['highway']
    if h not in('primary','secondary','tertiary','unclassified','residential','living_street','motorway_link','primary_link') or p.get('tunnel'): continue
    if not p.get('name') and h!='motorway_link': continue
    try: n_=int(p.get('lanes') or 2)
    except ValueError: n_=2
    g=ft(f).intersection(near); w=16 if h=='motorway_link' else 20 if h in('residential','living_street','unclassified') and n_<2 else min(60,n_*10+6)
    w=min((16,26,36,46,60),key=lambda k:abs(k-w))
    if not g.is_empty: rd[w]+=[q for q in getattr(g,'geoms',[g]) if q.length>1]
for w,G in sorted(rd.items()):
    m=linemerge(G).simplify(3); out.append(({'k':'rd','w':w},m))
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
# where two highways share the road (I-70 / I-71 south of downtown) only the shared label stays, centered between the two directions
lanes=[q for p,q in out if p['k']=='hw']; both=[(p,q) for p,q in out if p['k']=='hn' and ' / ' in p['n']]
def middle(q):
    pts=[]
    for d in np.arange(0,q.length+1,150):
        a=q.interpolate(d); o=[shapely.ops.nearest_points(l,a)[0] for l in lanes]; o=[x for x in o if 60<x.distance(a)<450]
        x=min(o,key=lambda x:x.distance(a)) if o else a; pts.append(((a.x+x.x)/2,(a.y+x.y)/2))
    return shapely.LineString(pts).simplify(25)
new=[]
for p,q in out:
    if p['k']!='hn': new.append((p,q)); continue
    if ' / ' in p['n']: new.append((p,middle(q))); continue
    for bp,b_ in both:
        if p['n'] in bp['n'].split(' / '): q=q.difference(b_.buffer(600))
    new+=[(p,e) for e in getattr(q,'geoms',[q]) if e.length>600]
out[:]=new
# railroads: active tracks above ground. Tracks within SIDE ft of a longer one are dropped, so a bundle reads as one line
SIDE=48; T=[ft(f).intersection(far) for f in load('raw/osm_rail_2026-12-25.geojson') if not f['properties'].get('tunnel') and f['properties'].get('service')!='crossover' and f['properties'].get('name')!='Mud Track']
T=[q for g in T if not g.is_empty for q in getattr(g,'geoms',[g]) if q.length>1]; m=linemerge(T); keep=[]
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
# owner request: drop the branch that ends here (west of the river by the Crew stadium). Fort Hayes was cut in v0.25.2 and put back in v0.27
CUT=[tf(shapely.Point(c),t) for c in ((-83.02123,39.97197),)]
rail=linemerge(keep); out+=[({'k':'rl'},q.simplify(4)) for q in getattr(rail,'geoms',[rail]) if not any(e.distance(shapely.Point(x))<30 for e in CUT for x in (q.coords[0],q.coords[-1]))]
print('rail miles',round(sum(q.length for q in T)/5280,1),'drawn',round(rail.length/5280,1))
if br: out+=[({'k':'br'},q.simplify(1)) for q in getattr(shapely.union_all(br),'geoms',[shapely.union_all(br)])]
json.dump({'type':'FeatureCollection','features':[{'type':'Feature','properties':p,'geometry':mapping(shapely.set_precision(tf(g,b),1e-6))} for p,g in out]},open('data/streets.geojson','w'),separators=(',',':'))
print(collections.Counter(p.get('r',p['k']) for p,_ in out),{p['n'] for p,_ in out if p['k']=='hn'}); print('main',sorted({p['n'] for p,_ in out if p.get('r')==1})); print('mid',sorted({p['n'] for p,_ in out if p.get('r')==2}))
