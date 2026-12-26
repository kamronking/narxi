"""Listing structure of four candidates. robots.txt respected."""
import re, time, json, requests
UA='NarxiBot/0.1 (+https://github.com/kamronking/narxi; price comparison)'
H={'User-Agent':UA,'Accept-Language':'ru-RU,ru;q=0.9'}
def g(u): time.sleep(1.2); return requests.get(u,headers=H,timeout=25)
for d in ['smartonshop.uz','nout.uz','maxcore.uz','hometech.uz']:
    t=g(f'https://{d}/robots.txt').text
    print('=====',d,'ROB',json.dumps(t[t.find('User-agent: *'):][:900] if d=='smartonshop.uz' else t[:900]))
u='https://nout.uz/product/lenovo-thinkpad-t14-g5-u5-135u/'; t=g(u).text
for m in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>',t,re.S):
    i=m.find('"offers"'); 
    if i>0: print('NOUT',m[i:i+600].replace('\n',' '))
sm=g('https://smartonshop.uz/sitemap.xml').text
p=re.findall(r'<loc>(https://smartonshop\.uz/ru/p/[^<]+)</loc>',sm); print('SMART products',len(p))
r=g('https://nout.uz/product-sitemap.xml').text; print('NOUTN',len(re.findall(r'<loc>[^<]*/product/',r)), len(re.findall(r'<loc>[^<]*/product/',g('https://nout.uz/product-sitemap2.xml').text)))
for d in ['maxcore.uz','hometech.uz']:
    h=g(f'https://{d}/').text
    links=sorted(set(re.findall(r'href="(https?://%s/[^"?#]+|/[^"?#]+)"'%d.replace('.',r'\.'),h)))
    cats=[x for x in links if re.search(r'/(catalog|category|proposals|rubric|group|c)/',x)]
    print('CATS',d,len(links),len(cats),cats[:80])
    print('OTHER',d,[x for x in links if x not in cats and '/proposal/' not in x and '.' not in x.split('/')[-1]][:50])
    for c in cats[:2]:
        u=c if c.startswith('http') else f'https://{d}{c}'
        t=g(u).text
        print('LIST',u,len(set(re.findall(r'/proposal/[^"#?]+',t))),re.findall(r'href="([^"]*(?:page|/p)[-/=]?\d+[^"]*)"',t)[:8])
        i=t.find('price-retail'); print('CARD',json.dumps(t[max(0,i-1500):i+400]))
