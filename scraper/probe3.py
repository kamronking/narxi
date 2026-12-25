# one-off: film narxi.site (our own site) as a vertical video about the New Year look
import subprocess, sys, time, base64, os, shutil, json
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'playwright'], check=True)
subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, stdout=subprocess.DEVNULL)
from playwright.sync_api import sync_playwright
W, H, S = 1080, 1920, 5   # S: the page runs S times slower while filmed, so playback is smooth
WRAP = '''<!doctype html><meta charset=utf-8><link href="https://fonts.googleapis.com/css2?family=Onest:wght@800&display=swap" rel=stylesheet>
<body style="margin:0;width:1080px;height:1920px;overflow:hidden;background:#062a20;font-family:Onest,sans-serif">
<div id=stage style="position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0;transition:transform 1.1s cubic-bezier(.65,0,.35,1)">
<iframe id=f style="border:0;width:432px;height:768px;transform:scale(2.5);transform-origin:0 0;background:#0f6b4f"></iframe></div>
<div style="position:fixed;left:50px;right:50px;top:1400px;display:flex;justify-content:center"><span id=cap style="background:#fff;color:#062a20;font-weight:800;font-size:58px;line-height:1.2;border-radius:36px;padding:24px 42px;text-align:center;box-shadow:0 20px 60px #000a;opacity:0;transition:opacity .3s,transform .45s cubic-bezier(.2,1.5,.4,1);transform:scale(.7)"></span></div>
<div id=end style="position:fixed;inset:0;background:radial-gradient(80% 50% at 50% 45%,#0f6b4f,#062a20);opacity:0;transition:opacity .6s;pointer-events:none">
<canvas id=sn width=1080 height=1920 style="position:absolute;inset:0"></canvas>
<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:48px;color:#fff;font-weight:800"><div style="font-size:92px;text-shadow:0 0 40px #ffd98a88">Yangi yil muborak!</div><div style="background:#c8f169;color:#062a20;font-size:96px;border-radius:44px;padding:30px 64px">narxi.site</div></div></div>
<script>
window.say=t=>{const s=cap;s.style.opacity=0;s.style.transform='scale(.7)';if(t)setTimeout(()=>{s.textContent=t;s.style.opacity=1;s.style.transform='scale(1)'},200)};
window.cam=(z,fx,fy)=>{const cl=(v,a)=>Math.max(a,Math.min(0,v));stage.style.transform=`translate(${cl(540-fx*2.5*z,1080-1080*z)}px,${cl(820-fy*2.5*z,1920-1920*z)}px) scale(${z})`};
const x=sn.getContext('2d'),F=Array.from({length:130},()=>({x:Math.random()*1080,y:Math.random()*1920,r:2+Math.random()*6,v:90+Math.random()*150,p:Math.random()*6}));let last=0;
(function d(t){requestAnimationFrame(d);const dt=Math.min(.1,(t-last)/1000||0);last=t;x.clearRect(0,0,1080,1920);x.fillStyle='#fff';x.globalAlpha=.7;x.beginPath();for(const f of F){f.y+=f.v*dt;f.p+=dt;f.x+=Math.sin(f.p)*30*dt;if(f.y>1930){f.y=-10}x.moveTo(f.x+f.r,f.y);x.arc(f.x,f.y,f.r,0,6.3)}x.fill()})(0);
</script>'''
INIT = '''try{localStorage.setItem('narxi_lang_set','1');localStorage.setItem('narxi_lang','"uz"');localStorage.setItem('narxi_theme','"dark"');localStorage.setItem('narxi_reg_ok','true');if(top!==self)sessionStorage.removeItem('nx_splash')}catch(e){}
(()=>{const S=%d,pn=performance.now.bind(performance),dn=Date.now,p0=pn(),d0=dn();
performance.now=()=>p0+(pn()-p0)/S;Date.now=()=>Math.round(d0+(dn()-d0)/S);
const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>raf(()=>f(performance.now()));
const st=setTimeout.bind(window),si=setInterval.bind(window);window.setTimeout=(f,ms,...a)=>st(f,(ms||0)*S,...a);window.setInterval=(f,ms,...a)=>si(f,(ms||0)*S,...a);
const slow=()=>{for(const a of document.getAnimations())if(a.playbackRate===1)a.updatePlaybackRate(1/S);raf(slow)};raf(slow)})()''' % S
SCROLL = '''([to,ms])=>new Promise(ok=>{const a=scrollY,t0=performance.now();(function s(){const p=Math.min(1,(performance.now()-t0)/ms),e=p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2;scrollTo(0,a+(to-a)*e);p<1?requestAnimationFrame(s):ok()})()})'''
HIDE = '<style>section:has(>.rail){display:none!important}</style>'   # videos must not name the dearest store
frames, marks, mode = [], [], {'winter': False}
os.makedirs('/tmp/fr', exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': W, 'height': H})
    ctx.add_init_script(INIT)
    def site(route):
        r = route.fetch(); t = r.text()
        if not mode['winter']:
            t = t.replace('return m===11||(m===0&&d.getDate()<=14)', 'return false').replace('if(!(m===11||(m===0&&d.getDate()<=14)))return;', 'return;')
        t = t.replace('</head>', HIDE + '</head>') if '</head>' in t else t + HIDE
        route.fulfill(response=r, body=t)
    ctx.route(lambda u: u.split('?')[0] == 'https://narxi.site/', site)
    ctx.route('https://narxi.site/__film', lambda r: r.fulfill(content_type='text/html', body=WRAP))
    pg = ctx.new_page(); pg.goto('https://narxi.site/__film'); pg.wait_for_timeout(1500)
    w = lambda sec: pg.wait_for_timeout(sec * 1000 * S)
    say = lambda t: pg.evaluate('t=>say(t)', t)
    cam = lambda z, fx=216, fy=384: pg.evaluate('a=>cam(...a)', [z, fx, fy])
    def load():
        pg.evaluate('()=>{document.getElementById("f").src="about:blank"}'); pg.wait_for_timeout(300)
        pg.evaluate('()=>{document.getElementById("f").src="https://narxi.site/"}')
        for _ in range(300):
            for f in pg.frames:
                if f != pg.main_frame and f.url == 'https://narxi.site/': return f
            pg.wait_for_timeout(50)
        raise RuntimeError('no frame')
    def mark(name):
        marks.append([name, (time.time() - frames[0][0]) / S])
    grid = lambda f: f.evaluate("document.querySelector('.pc').getBoundingClientRect().top+scrollY-90")
    f = load(); f.wait_for_selector('.pc', timeout=90000)
    for y in (500, 900, 1300, 1700, 0):
        f.evaluate('y=>scrollTo(0,y)', y); pg.wait_for_timeout(1000)
    f.evaluate('y=>scrollTo(0,y)', grid(f)); pg.wait_for_timeout(1500)
    cdp = ctx.new_cdp_session(pg)
    def on(ev):
        path = f'/tmp/fr/{len(frames):05d}.jpg'
        open(path, 'wb').write(base64.b64decode(ev['data'])); frames.append((ev['metadata']['timestamp'], path))
        cdp.send('Page.screencastFrameAck', {'sessionId': ev['sessionId']})
    cdp.on('Page.screencastFrame', on)
    cdp.send('Page.startScreencast', {'format': 'jpeg', 'quality': 90, 'maxWidth': W, 'maxHeight': H, 'everyNthFrame': 1})
    pg.wait_for_timeout(800)
    # 1. a short look at the ordinary site
    mark('start'); say('Oddiy kunlarda narxi.site'); f.evaluate(SCROLL, [grid(f) + 230, 2200]); w(.2)
    say('Endi esa…'); w(.8)
    # 2. switch: the N draws itself
    say(''); mode['winter'] = True; mark('switch'); f = load(); w(.5); say('Bayram keldi!')
    f.wait_for_selector('#snow', timeout=60000); f.wait_for_selector('.pc', timeout=60000); mark('winter')
    # 3. close-ups of what changed
    w(.5); cam(1.9, 130, 90); say('Yangi girlyanda'); mark('zoom'); w(1.7)
    cam(1.75, 140, 175); say('Yangi yil tabrigi'); mark('zoom'); w(1.5)
    cam(1.0); say('')
    f.wait_for_selector('#santa', timeout=60000); mark('santa'); say('Santa keldi!'); w(1.2)
    cam(1.35, 216, 250); w(1.4); say("Sovg'alar yog'ilyapti"); cam(1.0); w(3.6)
    # 4. products under the snow
    say("Qor ostida xarid"); mark('scroll'); f.evaluate(SCROLL, [grid(f), 2000]); cam(1.25, 216, 330); mark('zoom'); w(1.3)
    f.evaluate(SCROLL, [grid(f) + 330, 1600]); w(.3); cam(1.0)
    # 5. end card
    say(''); mark('end'); pg.evaluate("document.getElementById('end').style.opacity=1"); w(3.2); mark('stop')
    cdp.send('Page.stopScreencast'); pg.wait_for_timeout(300); b.close()
t0 = frames[0][0]
times = [(t - t0) / S for t, _ in frames]
total = marks[-1][1]
print('R frames', len(frames), 'seconds', round(total, 1), 'fps', round(len(frames) / total, 1))
print('R marks', [(n, round(t, 2)) for n, t in marks])
with open('/tmp/list.txt', 'w') as o:
    for i, (_, path) in enumerate(frames):
        nxt = times[i + 1] if i + 1 < len(frames) else total
        o.write(f"file '{path}'\nduration {max(nxt - times[i], .001):.4f}\n")
    o.write(f"file '{frames[-1][1]}'\n")
if not shutil.which('ffmpeg'):
    subprocess.run('sudo apt-get install -y -qq ffmpeg >/dev/null', shell=True, check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', '/tmp/list.txt', '-vf', f'fps=30,scale={W}:{H},format=yuv420p', '-t', f'{total:.2f}', '-c:v', 'libx264', '-crf', '21', '-preset', 'medium', '-movflags', '+faststart', 'narxi-bayram.mp4'], check=True)
json.dump(marks, open('marks.json', 'w'))
for c in (['config', 'user.name', 'narxi-bot'], ['config', 'user.email', 'narxi-bot@users.noreply.github.com'], ['add', '-f', 'narxi-bayram.mp4', 'marks.json'], ['commit', '-qm', 'holiday video v2'], ['push', '-qf', 'origin', 'HEAD:video/holiday-out']):
    subprocess.run(['git', *c], check=True)
