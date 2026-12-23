"""Builds data/lots.geojson from the raw county export.
True open area is measured from each shape (EPSG:3735, feet). The county ACRES field is the whole parcel, not the open part.
Records with the exact same shape (stacked condo units) become one map piece with a UNITS count. Touching lots are never merged."""
import json,re,sys,collections,warnings
warnings.filterwarnings('ignore')
from pyproj import Transformer
from shapely.geometry import shape,mapping,Polygon
from shapely.ops import unary_union,transform
T=Transformer.from_crs(4326,3735,always_xy=True).transform
z=json.load(open('data/downtown_district_simplified.json'))
za=transform(T,Polygon(z['A'][0])).buffer(0); zb=unary_union([transform(T,Polygon(r)).buffer(0) for r in z['B']])
dd=unary_union([za,zb]).buffer(5).buffer(-5)
F=json.load(open('raw/developable_land_curated_2026-12-22.geojson'))['features']
groups=collections.OrderedDict()
for f in F:
    g=shape(f['geometry'])
    groups.setdefault(g.normalize().wkb,[]).append((f['properties'],g))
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
      'TIER':'prime' if a>=.5 else 'infill' if a>=.1 else 'small','DD':zone,'PZ':pz,'MINF':(5 if five else 3) if zone=='in' else 1},
      'geometry':{'type':m['type'],'coordinates':r(m['coordinates'])}})
json.dump({'type':'FeatureCollection','features':out},open('data/lots.geojson','w'),separators=(',',':'))
P=[f['properties'] for f in out]
print(len(F),'records ->',len(out),'pieces; unique keys',len({p['KEY'] for p in P}))
for k in ('TIER','DD','PZ','MINF'): print(k,dict(collections.Counter(p[k] for p in P)))
print('sale dates',[p['SALEDATE'] for p in P[:5]],'acres total',round(sum(p['ACRES'] for p in P)))
for a in ('010-033868','010-028069','010-025267','010-039926'):
    print([ (p['ADDRESS'],p['ACRES'],p['PARCEL_ACRES'],p['DD'],p['PZ'],p['MINF']) for p in P if p['PARCELID'].startswith(a)])
