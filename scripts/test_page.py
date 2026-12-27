"""Phone and desktop check of index.html. Run from the repo root before every publish.
Needs: pip install playwright (plus a Chrome/Chromium), and npm install maplibre-gl@4.7.1 in some folder.
Usage: python3 scripts/test_page.py <folder holding node_modules> <output folder> [lot-key]
The page is copied to a temp folder with the map library swapped for the local copy, so it works offline."""
import re,shutil,subprocess,sys,tempfile,time,os
from playwright.sync_api import sync_playwright
nm,out=sys.argv[1],sys.argv[2]; key=sys.argv[3] if len(sys.argv)>3 else 'p-010-033868'
os.makedirs(out,exist_ok=True); R=tempfile.mkdtemp(); shutil.copytree('data',R+'/data'); shutil.copytree('img',R+'/img')
for f in ('maplibre-gl.js','maplibre-gl.css'): shutil.copy(f'{nm}/node_modules/maplibre-gl/dist/{f}',R)
s=open('index.html').read()
s=re.sub(r'https://cdnjs[^"]*maplibre-gl\.css','maplibre-gl.css',s); s=re.sub(r'https://cdnjs[^"]*maplibre-gl\.min\.js','maplibre-gl.js',s)
open(R+'/index.html','w').write('\n'.join(l for l in s.split('\n') if 'fonts.g' not in l))
srv=subprocess.Popen([sys.executable,'-m','http.server','8779','-d',R],stdout=-3,stderr=-3); time.sleep(1); bad=[]
def check(n,ok):
    print('PASS' if ok else 'FAIL',n); ok or bad.append(n)
try:
  with sync_playwright() as p:
    exe=next((e for e in ('/usr/bin/google-chrome','/usr/bin/chromium') if os.path.exists(e)),None)
    b=p.chromium.launch(executable_path=exe,args=['--no-sandbox','--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    def page(n,w,h,hs):
        g=b.new_page(viewport={'width':w,'height':h}); g.errs=[]; g.on('pageerror',lambda e:g.errs.append(str(e)))
        g.goto('http://localhost:8779/index.html'+hs); g.wait_for_timeout(4500); g.screenshot(path=f'{out}/{n}.png'); check(n+' loads without errors',not g.errs); return g
    page('home',390,844,'')
    g=page('map',390,844,'#map'); check('search box shows',g.is_visible('#q'))
    g=page('site',390,844,'#'+key); n=lambda i:float(re.sub(r'[^\d.]','',g.inner_text(i)))
    a=n('#oSf'); f=int(g.input_value('#fl')); new=min(20,f*2)
    g.eval_on_selector('#fl','(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',new); check('building size follows floors',abs(n('#oSf')/a-new/f)<.001)
    r=n('#oRent'); g.eval_on_selector('#rn','e=>{e.value=40;e.dispatchEvent(new Event("input"))}'); check('rent follows slider',n('#oRent')!=r)
    g.eval_on_selector('#rn','e=>{e.value=30;e.dispatchEvent(new Event("input"))}'); r=n('#oRent'); h=n('#oHomes')
    g.eval_on_selector('#mix input','e=>{e.value=100;e.dispatchEvent(new Event("input",{bubbles:true}))}'); check('more studios means more apartments and more rent',n('#oHomes')>h and n('#oRent')>r)
    check('apartment types add up',sum(int(x.split()[0].replace(',','')) for x in g.eval_on_selector_all('#mk span','a=>a.map(e=>e.textContent)'))==n('#oHomes'))
    g.click('#cus summary'); g.wait_for_timeout(300); v={}
    for k in ('court','tower','box'): g.check(f'#shp input[value={k}]'); g.wait_for_timeout(300); v[k]=n('#oSf')
    fl=int(g.input_value('#fl')); lot=v['box']/fl/(int(g.input_value('#cv'))/100); check('box is the maximum, courtyard and tower are smaller and equal',v['court']==v['tower'] and abs(v['court']/v['box']-.84*(min(fl,8)+max(0,fl-8)/2)/fl)<.001 and not g.errs)
    g.click('#add'); g.wait_for_timeout(1200); check('add-lots mode opens',g.is_visible('#done')); g.click('#done'); g.wait_for_timeout(800)
    s=page('shared',390,844,'#'+key+'&floors=12&share=50&rent=40&shape=court&mix=20,60,90&side=1'); v=[s.input_value(x) for x in ('#fl','#cv','#rn')]+[s.locator('#mix input').nth(1).input_value()]; check('shared link opens the same building',v==['12','50','40','60'] and s.is_visible('.got'))
    s.click('#shareBtn'); check('share link carries the settings',s.input_value('#shareUrl').endswith('#'+key+'&floors=12&share=50&rent=40&shape=court&mix=20,60,90&side=1')); s.click('#shareClose'); s.click('#fresh'); check('start fresh clears it',s.input_value('#cv')=='65' and not s.is_visible('.got'))
    q=page('short',390,450,'#'+key); r=q.evaluate("[document.querySelector('#panel').getBoundingClientRect().top,parseInt(document.querySelector('.maplibregl-ctrl-scale').textContent),document.querySelector('.maplibregl-ctrl-scale').textContent]"); check('short window keeps the lot close and the map visible',r[0]>230 and r[1]<=500 and 'ft' in r[2])
    for w,h in ((390,450),(390,664),(390,844)):
        q=page(f'tap{h}',w,h,'#map'); q.evaluate("k=>{location.hash=k}",key); q.wait_for_timeout(2500); q.screenshot(path=f'{out}/tap{h}.png'); m=q.evaluate('''()=>{var d=document.createElement('canvas'),c=document.querySelector('#map canvas');return new Promise(r=>{requestAnimationFrame(()=>r([document.querySelector('#panel').getBoundingClientRect().top,innerHeight]))})}''')
        from PIL import Image
        im=Image.open(f'{out}/tap{h}.png').convert('RGB'); red=[y for y in range(100,int(m[0])) for x in range(20,330,4) if (lambda c:c[0]>225 and c[1]<70 and c[2]<100)(im.getpixel((x,y)))]
        check(f'building is in view above the menu at {h} px tall',bool(red) and max(red)<m[0]-12)
    page('desktop',1200,760,'#'+key); b.close()
finally: srv.kill(); shutil.rmtree(R)
print('screenshots in',out); sys.exit(bool(bad))
