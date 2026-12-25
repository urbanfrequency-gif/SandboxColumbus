"""Turns LiDAR tiles into small 2.5 ft grids (ground brightness, ground and top height) for build_ground.py and missing_buildings.py.
Usage: python3 scripts/lidar_grids.py <folder of .laz tiles> <output folder>   (damaged downloads are listed as BAD: fetch those again)"""
import glob,sys,re,numpy as np,laspy,os
# per tile 2ft rasters: ground intensity mean, ground z, top z, multi-return share
C=2.5
for f in glob.glob(sys.argv[1]+'/*.laz'):
    n=re.search(r'BS\d+',f).group(0); o=f'{sys.argv[2]}/{n}.npz'
    if os.path.exists(o): continue
    try: l=laspy.read(f)
    except Exception: print('BAD',n); continue 
    x,y,z=map(np.asarray,(l.x,l.y,l.z)); c=np.asarray(l.classification); I=np.asarray(l.intensity).astype(float); nr=np.asarray(l.number_of_returns)
    x0,y0=np.floor(l.header.mins[:2]/1250+.01)*1250; W=500
    i=((x-x0)/C).astype(int).clip(0,W-1)+W*((y-y0)/C).astype(int).clip(0,W-1)
    g=(c==2); cnt=np.bincount(i[g],minlength=W*W); si=np.bincount(i[g],I[g],W*W)/np.maximum(cnt,1); sz=np.bincount(i[g],z[g],W*W)/np.maximum(cnt,1)
    top=np.full(W*W,-1e9); k=(c==1); np.maximum.at(top,i[k],z[k]); ck=np.bincount(i[k],minlength=W*W); m=np.bincount(i[k&(nr>1)],minlength=W*W)
    np.savez_compressed(o,x0=x0,y0=y0,cnt=cnt.reshape(W,W),I=si.reshape(W,W),z=sz.reshape(W,W),top=top.reshape(W,W),ck=ck.reshape(W,W),m=m.reshape(W,W)); print(n,x0,y0,len(x),np.unique(c),np.percentile(I[g],[5,50,95]),flush=True)
