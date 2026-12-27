"""Builds data/lots.geojson from the raw county export.
True open area is measured from each shape (EPSG:3735, feet). The county ACRES field is the whole parcel, not the open part.
Records with the exact same shape (stacked condo units) become one map piece with a UNITS count. Touching lots are never merged.
Lots with buildings cut out are first simplified by scripts/clean_shapes.py (small cutouts filled, building side cut off).
Slivers: where a building was cut out of a parcel, strips narrower than MIN_WIDTH and scraps under MIN_PART sf are trimmed.
Strips next to open land with the same owner are kept, and lots with no building cut out are left alone."""
import os,json,re,sys,collections,warnings
warnings.filterwarnings('ignore')
from pyproj import Transformer
from shapely.geometry import shape,mapping,Polygon,MultiPolygon
from shapely.strtree import STRtree
from shapely.ops import unary_union,transform
T=Transformer.from_crs(4326,3735,always_xy=True).transform
z=json.load(open('data/downtown_district_simplified.json'))
za=transform(T,Polygon(z['A'][0])).buffer(0); zb=unary_union([transform(T,Polygon(r)).buffer(0) for r in z['B']])
dd=unary_union([za,zb]).buffer(5).buffer(-5)
F=json.load(open('raw/developable_land_curated_2026-12-22.geojson'))['features']
F+=json.load(open('raw/added_lots.geojson'))['features']   # open land the county has no tax parcel for, added at the owner's request
REMOVE={'VNP-PARK'}   # owner request: Thurber Park is an actual park, not a site
F=[f for f in F if (f['properties']['PARCELID'] or '').strip() not in REMOVE]
groups=collections.OrderedDict()
for f in F:
    g=shape(f['geometry'])
    groups.setdefault(g.normalize().wkb,[]).append((f['properties'],g))
MIN_WIDTH,MIN_PART=20,500
back=Transformer.from_crs(3735,4326,always_xy=True).transform
B=[shape(f['geometry']).buffer(0) for f in json.load(open('raw/building_footprints_v1.geojson'))['features'] if f['geometry']]
bt=STRtree(B)
def owner_id(n): return re.sub(r'\bCOMPANY\b','CO',re.sub(r'[^A-Z0-9 ]','',(n or '').upper()))
geo={k:transform(T,v[0][1]).buffer(0) for k,v in groups.items()}
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from clean_shapes import clean,polys
cutset=set(); filled=halved=0; before=after=0; raw_geo=dict(geo); gk=list(geo); gt=STRtree([geo[k] for k in gk])
FILL=set(json.load(open('data/fill_lots.json'))['parcels']); whole=unary_union(list(raw_geo.values()))
for k,g in raw_geo.items():
    p=groups[k][0][0]
    if p['PARCELID'] in FILL:
        n=unary_union([g,g.convex_hull.difference(whole)]).buffer(.1,join_style=2).buffer(-.1,join_style=2)
        assert abs(n.area/p['Shape_Area']-1)<.02,('full outline does not match parcel size',p['SITEADDRESS'],n.area,p['Shape_Area'])
        geo[k]=n; p['_FILL']=1; groups[k][0]=(p,transform(back,n)); continue
    if (p.get('Shape_Area') or 0)<=1.02*g.area and not any(q.interiors for q in polys(g)): continue
    z=g.buffer(1); n,fi,dr,big=clean(g,[B[j] for j in bt.query(z) if B[j].intersects(z)])
    if fi>5:  # a fill must never cover another lot
        other=[raw_geo[gk[j]] for j in gt.query(n) if gk[j]!=k]
        n=n.difference(unary_union(other).difference(g)) if other else n
        filled+=1
    halved+=big>0; before+=g.area; after+=n.area; cutset.add(k)
    geo[k]=n; groups[k][0]=(p,transform(back,n))
print('cutouts: filled',filled,'halved',halved,'open acres',round(before/43560,1),'->',round(after/43560,1))
owners=collections.defaultdict(list)
for k,v in groups.items(): owners[owner_id(v[0][0]['OWNERNME1']) or k].append(k)
h=MIN_WIDTH/2; gone=[]; trimmed=0; cut_sf=0
for ks in owners.values():
    wide=unary_union([geo[k].buffer(.5) for k in ks]).buffer(-h-.5,join_style=2).buffer(h+1,join_style=2)
    for k in ks:
        g=geo[k]; p=groups[k][0][0]
        if k not in cutset: continue
        n=g.intersection(wide); q=[a for a in getattr(n,'geoms',[n]) if a.geom_type=='Polygon' and a.area>=MIN_PART]
        lost=g.area-sum(a.area for a in q); cut_sf+=lost
        if not q: gone.append((p['SITEADDRESS'],round(g.area))); del groups[k]; continue
        if lost>50: trimmed+=1; groups[k][0]=(p,transform(back,MultiPolygon(q)))
# whole lots that are never 10 ft wide can't hold a building; the 25 ft neighbor rule still joins the lots beside them
STRIP=10; strips=[k for k in groups if transform(T,groups[k][0][1]).buffer(0).buffer(-STRIP/2).is_empty]
print('strip lots removed',len(strips),[(groups[k][0][0]['SITEADDRESS'],round(transform(T,groups[k][0][1]).area)) for k in strips])
for k in strips: del groups[k]
# small lots with no other site within 25 ft can't be combined with anything, so they go
LONE=1500; gk=list(groups); gg=[transform(T,groups[k][0][1]).buffer(0) for k in gk]; gt=STRtree(gg)
lone=[k for i,k in enumerate(gk) if gg[i].area<LONE and not any(j!=i and gg[i].distance(gg[j])<=25 for j in gt.query(gg[i].buffer(25)))]
print('lone small lots removed',[groups[k][0][0]['SITEADDRESS'] for k in lone])
for k in lone: del groups[k]
print('slivers: trimmed',trimmed,'pieces, removed',len(gone),'pieces,',round(cut_sf/43560,2),'acres',gone)
def r(c): return [round(c[0],6),round(c[1],6)] if isinstance(c[0],(int,float)) else [r(x) for x in c]
s=lambda v:(v or '').strip() if isinstance(v,str) or v is None else str(v)
seen=collections.Counter(); out=[]
for rows in groups.values():
    p,g=rows[0]; ft=transform(T,g); sf=ft.area
    if sf<1: continue
    pt=ft.representative_point(); d=dd.boundary.distance(pt); inside=dd.contains(pt)
    zone='edge' if d<150 else 'in' if inside else 'out'
    pz='' if zone!='in' else 'A' if za.contains(pt) else 'B'
    if pz and (za.boundary.distance(pt)<150): pz=''
    addr=s(p['SITEADDRESS']); n=len(rows)
    five=bool(re.search(r'\b(HIGH|BROAD|THIRD|3RD|MARCONI)\b',addr)) or (re.search(r'\bFRONT\b',addr) and g.centroid.y<39.969)
    key=re.sub(r'[^a-z0-9]+','-',s(p['PARCELID']).lower()).strip('-') or 'x'
    seen[key]+=1
    if seen[key]>1: key+='-%d'%seen[key]
    cls=s(p['CLASSDSCRP']); own=s(p['OWNERNME1'])
    if n>1 and len({s(q['OWNERNME1']) for q,_ in rows})>1: own=''
    h=g.simplify(0.0000012); h=g if h.is_empty else h
    m=mapping(h); a=sf/43560
    out.append({'type':'Feature','properties':{'KEY':'p-'+key,'PARCELID':s(p['PARCELID']),'ADDRESS':addr,'OWNER':own,'SF':round(sf),
      'ACRES':round(a,3),'PARCEL_ACRES':round(p['ACRES'] or 0,2),'CLASS':cls,'CONDO':'CONDO' in cls.upper(),'UNITS':n,
      'SALEDATE':s(p['SALEDATE'])[:10],'SALEPRICE':(p['SALEPRICE'] or 0) if n==1 else 0,'LAND':(p['LNDVALUEBASE'] or 0) if n==1 else 0,
      **({'NOREC':1} if p.get('NOREC') else {}),'FILL':bool(p.get('_FILL')),'TIER':'prime' if a>=.5 else 'infill' if a>=.1 else 'small','DD':zone,'PZ':pz,'MINF':(5 if five else 3) if zone=='in' else 1},
      'geometry':{'type':m['type'],'coordinates':r(m['coordinates'])}})
json.dump({'type':'FeatureCollection','features':out},open('data/lots.geojson','w'),separators=(',',':'))
P=[f['properties'] for f in out]
print(len(F),'records ->',len(out),'pieces; unique keys',len({p['KEY'] for p in P}))
for k in ('TIER','DD','PZ','MINF'): print(k,dict(collections.Counter(p[k] for p in P)))
print('sale dates',[p['SALEDATE'] for p in P[:5]],'acres total',round(sum(p['ACRES'] for p in P)))
for a in ('010-033868','010-028069','010-025267','010-039926'):
    print([ (p['ADDRESS'],p['ACRES'],p['PARCEL_ACRES'],p['DD'],p['PZ'],p['MINF']) for p in P if p['PARCELID'].startswith(a)])

# tag each 3D building with the lots it stands on, so the page can hide it while that lot is being tested
b=json.load(open('data/buildings.geojson')); ls=[transform(T,shape(f['geometry'])).buffer(0) for f in out]; lt=STRtree(ls); tagged=0
for f in b['features']:
    g=transform(T,shape(f['geometry'])).buffer(0); on=[out[j]['properties']['KEY'] for j in lt.query(g) if g.intersection(ls[j]).area>.1*g.area]
    f['properties'].pop('on',None)
    if on: f['properties']['on']='|'.join(on)+'|'; tagged+=1
json.dump(b,open('data/buildings.geojson','w'),separators=(',',':')); print('buildings standing on a lot',tagged)
