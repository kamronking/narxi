# one-off: film narxi.site (our own site) as a vertical video, before and after the New Year look
import subprocess, sys, time, base64, os, shutil
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'playwright'], check=True)
subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, stdout=subprocess.DEVNULL)
from playwright.sync_api import sync_playwright
W, H, K = 1080, 1920, 2.5
WRAP = '''<!doctype html><meta charset=utf-8><link href="https://fonts.googleapis.com/css2?family=Onest:wght@800&display=swap" rel=stylesheet>
<body style="margin:0;width:1080px;height:1920px;overflow:hidden;background:#062a20;font-family:Onest,sans-serif">
<iframe id=f style="border:0;width:432px;height:768px;transform:scale(2.5);transform-origin:0 0;background:#0f6b4f"></iframe>
<div id=cap style="position:fixed;left:60px;right:60px;top:1330px;display:flex;justify-content:center"><span style="background:#c8f169;color:#062a20;font-weight:800;font-size:54px;line-height:1.2;border-radius:34px;padding:22px 40px;text-align:center;box-shadow:0 20px 50px #0008;opacity:0;transition:opacity .35s,transform .35s;transform:translateY(20px)"></span></div>
<div id=end style="position:fixed;inset:0;background:#062a20;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:40px;color:#fff;opacity:0;transition:opacity .6s;pointer-events:none;font-weight:800">
<div style="font-size:78px">Yangi yil muborak!</div><div style="background:#c8f169;color:#062a20;font-size:88px;border-radius:40px;padding:28px 60px">narxi.site</div></div>
<script>window.say=t=>{const s=document.querySelector('#cap span');s.style.opacity=0;s.style.transform='translateY(20px)';if(t)setTimeout(()=>{s.textContent=t;s.style.opacity=1;s.style.transform='none'},250)}</script>'''
INIT = '''try{localStorage.setItem('narxi_lang_set','1');localStorage.setItem('narxi_lang','"uz"');localStorage.setItem('narxi_theme','"dark"');localStorage.setItem('narxi_reg_ok','true');if(top!==self)sessionStorage.removeItem('nx_splash')}catch(e){}'''
SCROLL = '''([to,ms])=>new Promise(ok=>{const a=scrollY,t0=performance.now();(function s(t){const p=Math.min(1,(t-t0)/ms),e=p<.5?2*p*p:1-Math.pow(-2*p+2,2)/2;scrollTo(0,a+(to-a)*e);p<1?requestAnimationFrame(s):ok()})(t0)})'''
frames, mode = [], {'winter': False}
os.makedirs('/tmp/fr', exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': W, 'height': H})
    ctx.add_init_script(INIT)
    def site(route):
        r = route.fetch(); t = r.text()
        if not mode['winter']:
            t = t.replace('return m===11||(m===0&&d.getDate()<=14)', 'return false').replace('if(!(m===11||(m===0&&d.getDate()<=14)))return;', 'return;')
        # videos must not name the most expensive store: leave the price-gap rail out of the shot
        t = t.replace('</head>', '<style>section:has(>.rail){display:none!important}</style></head>') if '</head>' in t else t + '<style>section:has(>.rail){display:none!important}</style>'
        route.fulfill(response=r, body=t)
    ctx.route(lambda u: u.split('?')[0] in ('https://narxi.site/', 'https://narxi.site/w'), site)
    ctx.route('https://narxi.site/__film', lambda r: r.fulfill(content_type='text/html', body=WRAP))
    pg = ctx.new_page(); pg.goto('https://narxi.site/__film'); pg.wait_for_timeout(1500)
    def load(url):
        pg.evaluate('u=>document.getElementById("f").src=u', url)
    def frame():
        for _ in range(100):
            for f in pg.frames:
                if f != pg.main_frame and f.url.startswith('https://narxi.site/'): return f
            pg.wait_for_timeout(100)
        raise RuntimeError('no frame')
    def warm():
        f = frame(); f.wait_for_selector('.pc', timeout=30000)
        for y in (500, 900, 1300, 1700, 0):
            f.evaluate('y=>scrollTo(0,y)', y); f.wait_for_timeout(900)
        return f
    # warm the image cache for both looks before filming
    load('https://narxi.site/'); warm()
    cdp = ctx.new_cdp_session(pg)
    def on(ev):
        path = f'/tmp/fr/{len(frames):05d}.jpg'
        open(path, 'wb').write(base64.b64decode(ev['data'])); frames.append((ev['metadata']['timestamp'], path))
        cdp.send('Page.screencastFrameAck', {'sessionId': ev['sessionId']})
    cdp.on('Page.screencastFrame', on)
    f = frame()
    cdp.send('Page.startScreencast', {'format': 'jpeg', 'quality': 90, 'maxWidth': W, 'maxHeight': H, 'everyNthFrame': 1})
    say = lambda t: pg.evaluate('t=>say(t)', t)
    def grid_y(f): return f.evaluate("document.querySelector('.pc').getBoundingClientRect().top+scrollY-90")
    pg.wait_for_timeout(400); say('Bu — narxi.site'); pg.wait_for_timeout(1600)
    f.evaluate(SCROLL, [grid_y(f), 1800]); say("Bir xil tovar, turli narx"); pg.wait_for_timeout(1800)
    f.evaluate(SCROLL, [grid_y(f) + 330, 1500]); pg.wait_for_timeout(800)
    imgs = f.evaluate("[...document.querySelectorAll('.pc img')].filter(i=>i.complete&&i.naturalWidth>0).length"); print('R images loaded', imgs)
    say('Endi esa… bayram!'); pg.wait_for_timeout(1400); say('')
    mode['winter'] = True; load('https://narxi.site/w'.replace('/w', '/'))
    pg.wait_for_timeout(2200); f = frame(); f.wait_for_selector('.pc', timeout=30000)
    say("Saytimizda qor yog'yapti"); pg.wait_for_timeout(1800)
    try:
        f.wait_for_selector('#santa', timeout=9000); say("Santa sovg'a tashlayapti!")
    except Exception as e:
        print('R no santa', e)
    pg.wait_for_timeout(5200)
    f.evaluate(SCROLL, [grid_y(f), 1800]); say('Narxlarni solishtiring — tejang'); pg.wait_for_timeout(1600)
    f.evaluate(SCROLL, [grid_y(f) + 330, 1500]); pg.wait_for_timeout(1000)
    say(''); pg.evaluate("document.getElementById('end').style.opacity=1"); pg.wait_for_timeout(2600)
    cdp.send('Page.stopScreencast'); pg.wait_for_timeout(300); b.close()
dur = frames[-1][0] - frames[0][0]
print('R frames', len(frames), 'seconds', round(dur, 1))
with open('/tmp/list.txt', 'w') as o:
    for (t, path), (t2, _) in zip(frames, frames[1:] + [(frames[-1][0] + .5, '')]):
        o.write(f"file '{path}'\nduration {max(t2 - t, .001):.3f}\n")
    o.write(f"file '{frames[-1][1]}'\n")
if not shutil.which('ffmpeg'):
    subprocess.run('sudo apt-get install -y -qq ffmpeg >/dev/null', shell=True, check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', '/tmp/list.txt', '-vf', f'fps=30,scale={W}:{H},format=yuv420p', '-c:v', 'libx264', '-crf', '22', '-preset', 'medium', '-movflags', '+faststart', 'narxi-bayram.mp4'], check=True)
print('R size', os.path.getsize('narxi-bayram.mp4'))
for c in (['config', 'user.name', 'narxi-bot'], ['config', 'user.email', 'narxi-bot@users.noreply.github.com'], ['add', '-f', 'narxi-bayram.mp4'], ['commit', '-qm', 'holiday video'], ['push', '-qf', 'origin', 'HEAD:video/holiday-out']):
    subprocess.run(['git', *c], check=True)
