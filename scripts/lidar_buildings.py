"""Splits building footprints into sections at their real roof heights, using USGS 3DEP LiDAR tiles (EPSG:6549-type Ohio South feet, same grid as the county data).
Usage: python3 scripts/lidar_buildings.py <folder of .laz tiles> <output geojson>
Optional third argument: comma-separated OBJECTIDs, to run just those.
Only buildings fully inside the tiles are changed. Output is in feet; heights are above the ground beside each building."""
import sys,glob,json,numpy as np,laspy,shapely
from shapely.geometry import shape,mapping,box
from shapely.ops import unary_union
from scipy import ndimage as nd
from rasterio import features,transform as rt
MINH=100             # only buildings this tall (county ft) get LiDAR shapes; the rest stay simple boxes
BLOCKS={3708}         # county footprints that lump many separate buildings together: always split by LiDAR, open ground between them dropped
TRUST={1563,2934}|{2975,3029,2896,3370,2936,2438,1955,3223,3520,3350,1866,1632,2037,2695,3278,2514,3169,2306,2651,2735,2848}     # LiDAR height is right here even though the county differs: Municipal Court (19 floors, published at 288 ft; county says 333), and State Auto, where the county lumps the tower and the parking garage into one 322 ft outline. The second group (v0.36.3): county height far above the scan, and the March 24, 2026 aerial photo or an unchanged outline shows the same building; 2735 and 2848 go through split_mixed.py
AROUND=300           # buildings this close (ft) to a BLOCKS footprint get LiDAR shapes whatever their height
CELL,STEP,MINSEC=2,8,400   # grid ft, height jump that starts a new section ft, smallest section sf
def sections(g,x,y,z,ground):
    b=g.buffer(4).bounds; w,h=int((b[2]-b[0])/CELL)+1,int((b[3]-b[1])/CELL)+1; T=rt.from_origin(b[0],b[1]+h*CELL,CELL,CELL)
    c=((x-b[0])/CELL).astype(int); r=((b[1]+h*CELL-y)/CELL).astype(int); ok=(c>=0)&(c<w)&(r>=0)&(r<h)
    top=np.full((h,w),-1e9); np.maximum.at(top,(r[ok],c[ok]),z[ok]); mask=features.rasterize([g],(h,w),transform=T).astype(bool)
    have=top>-1e8
    if (have&mask).sum()<.4*mask.sum(): return None
    top=top[tuple(nd.distance_transform_edt(~(have&mask),return_distances=False,return_indices=True))]
    top=nd.median_filter(top,size=7)
    lab=np.zeros((h,w),int); n=0
    # flood regions whose neighbouring cells differ by less than STEP/2, starting from flat areas
    flat=mask&(nd.maximum_filter(top,3)-nd.minimum_filter(top,3)<STEP/2); lab,n=nd.label(flat)
    if n==0: lab,n=nd.label(mask)
    size=nd.sum(mask,lab,range(n+1))*CELL*CELL; lab[np.isin(lab,np.where(size<MINSEC)[0])]=0
    # tapering tops (like LeVeque Tower) have no flat roof: cut what's left into 40 ft height bands, ignoring thin walls
    m=n+1
    for lo in range(int(top[mask].min()),int(top[mask].max())+1,40):
        band=nd.binary_opening(mask&(lab==0)&(top>=lo)&(top<lo+40),np.ones((4,4))); L,k=nd.label(band); cnt=np.bincount(L.ravel()); ob=nd.find_objects(L)
        for q in range(1,k+1):
            if cnt[q]*CELL*CELL>=MINSEC/2: a=ob[q-1]; lab[a][L[a]==q]=m; m+=1
    if not lab.any(): lab=mask.astype(int)
    i=nd.distance_transform_edt(lab==0,return_distances=False,return_indices=True); lab=np.where(mask,lab[tuple(i)],0)
    ids=[int(k) for k in np.unique(lab) if k]; ob=dict(enumerate(nd.find_objects(lab),1)); size=np.bincount(lab.ravel()).tolist()
    med=lambda k:float(np.median(top[ob[k]][lab[ob[k]]==k]))-ground
    hh={k:med(k) for k in ids}
    # merge touching sections of nearly the same height
    ch=True
    while ch and len(ids)>1:
        ch=False
        for k in sorted(ids,key=lambda k:size[k]):
            a=tuple(slice(max(0,o.start-1),o.stop+1) for o in ob[k]); w_=lab[a]
            near=[int(q) for q in np.unique(w_[nd.binary_dilation(w_==k)&(w_!=k)&(w_>0)])]
            if not near: continue
            q=min(near,key=lambda q:abs(hh[q]-hh[k]))
            if abs(hh[q]-hh[k])<STEP or size[k]*CELL*CELL<MINSEC/2:
                w_[w_==k]=q; ids.remove(k); size[q]+=size[k]; size[k]=0
                ob[q]=tuple(slice(min(o.start,t.start),max(o.stop,t.stop)) for o,t in zip(ob[q],ob[k])); hh[q]=med(q); ch=True; break
    ps=[(shape(s),int(v)) for s,v in features.shapes(lab.astype('int32'),mask=lab>0,transform=T)]
    geo=shapely.coverage_simplify([p for p,_ in ps],5) if len(ps)>1 else [ps[0][0]]
    if len(ps)==1: return [(g,hh[ps[0][1]])]
    out=[]; rest=g
    for p,v in sorted(zip(geo,[v for _,v in ps]),key=lambda t:-t[0].area):
        q=p.intersection(g)
        if q.area>40: out.append((q,hh[v])); rest=rest.difference(q)
    for q in getattr(rest,'geoms',[rest]):   # slim leftovers along the outline join the section they touch most
        if q.area<1: continue
        i=max(range(len(out)),key=lambda i:out[i][0].buffer(.5).intersection(q).area); out[i]=(unary_union([out[i][0].buffer(.05),q]).intersection(g),out[i][1])
    return out
def tall():
    F=json.load(open('raw/building_footprints_v1.geojson'))['features']
    A=[(shape(f['geometry']).buffer(0),f['properties']) for f in F]; hub=unary_union([g for g,p in A if p['OBJECTID'] in BLOCKS])
    return [(g,p) for g,p in A if (p['Roof_Height'] or 0)>=MINH or p['OBJECTID'] in TRUST or (g.area>=1500 and g.distance(hub)<AROUND)]
def tile_urls():   # listed tiles (1250 ft grid) that the tall buildings touch
    urls=open('docs/lidar_tiles_downtown.txt').read().split(); want=set()
    for g,p in tall():
        b=g.buffer(30).bounds
        for i in range(int(b[0]//1250),int(b[2]//1250)+1):
            for j in range(int(b[1]//1250),int(b[3]//1250)+1): want.add(f"BS{i*1250//1000}{j*1250//1000:04d}")
    return [u for u in urls if any(n+'.laz' in u for n in want)]
if __name__=='__main__':
    todo=tall(); only=set(map(int,sys.argv[3].split(','))) if len(sys.argv)>3 else None
    if only: todo=[t for t in todo if t[1]['OBJECTID'] in only]
    near=shapely.STRtree([g.buffer(30).envelope for g,p in todo])
    X,Y,Z,GX=[],[],[],[]; tiles=[]
    for f in glob.glob(sys.argv[1]+'/*.laz'):   # keep only the points around tall buildings, so memory stays small
        l=laspy.read(f); c=np.asarray(l.classification); x,y,z=np.asarray(l.x),np.asarray(l.y),np.asarray(l.z)
        a=l.header.mins; e=l.header.maxs; tiles.append(box(a[0]-1,a[1]-1,e[0]+1,e[1]+1))
        k=np.zeros(len(x),bool)
        for i in near.query(tiles[-1]):
            q=near.geometries[i].bounds; k|=(x>q[0])&(x<q[2])&(y>q[1])&(y<q[3])
        u=k&(c==1); X.append(x[u]);Y.append(y[u]);Z.append(z[u]); v=k&(c==2); GX.append(np.c_[x[v],y[v],z[v]])
    X,Y,Z=map(np.concatenate,(X,Y,Z)); G=np.concatenate(GX); area=unary_union(tiles); out=[]
    for g,p in todo:
        if not g.within(area): print('not covered by tiles:',p['OBJECTID']); continue
        a=g.buffer(30).bounds; n=(G[:,0]>a[0])&(G[:,0]<a[2])&(G[:,1]>a[1])&(G[:,1]<a[3]); ground=float(np.median(G[n,2])) if n.sum()>50 else p['Base_Elev']
        b=g.bounds; k=(X>b[0])&(X<b[2])&(Y>b[1])&(Y<b[3])
        k[np.where(k)[0]]=shapely.contains_xy(g,X[k],Y[k])
        if k.sum()<100: continue
        hi=np.percentile(Z[k],99.9)-ground
        block=p['OBJECTID'] in BLOCKS
        if not block and p['OBJECTID'] not in TRUST and abs((p['Roof_Height'] or 0)-hi)>30:   # flight and county disagree: probably built or changed since 2022
            print('left on county height:',p['OBJECTID'],g.centroid.wkt[:40],'county',round(p['Roof_Height'] or 0),'lidar',round(hi)); continue
        if block:   # add the ground points, so streets and plazas inside the outline are not filled in as building
            v=shapely.contains_xy(g,G[:,0],G[:,1]); s=sections(g,np.r_[X[k],G[v,0]],np.r_[Y[k],G[v,1]],np.r_[Z[k],G[v,2]],ground)
        else: s=sections(g,X[k],Y[k],Z[k],ground)
        if not s: continue
        s=[(q,max(h,8)) for q,h in s if h>(15 if block else 4)]
        for q,h in s: out.append({'type':'Feature','properties':{'id':p['OBJECTID'],'h':round(h,1),'county':round(p['Roof_Height'] or 0,1),'n':len(s)},'geometry':mapping(q)})
    json.dump({'type':'FeatureCollection','features':out},open(sys.argv[2],'w'))
    print('buildings',len({f['properties']['id'] for f in out}),'sections',len(out))
