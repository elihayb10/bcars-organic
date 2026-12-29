"""מה צריך להכין היום: python3 zero-km/need.py
קורא מהאתר את רכבי 0 ק"מ ומשווה ל-stages.json. לכל רכב שחסרה לו במה מדפיס גם את צילומי הגלריה."""
import json,os,re,sys,time,urllib.request,urllib.parse
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36'
def get(u):
    u=urllib.parse.quote(u,safe=':/?&=%')
    for n in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=40) as r:
                if 'abuse.spd' not in r.geturl():return r.read().decode('utf8')
        except Exception as e:print('ניסיון',n+1,type(e).__name__,getattr(e,'code',''),file=sys.stderr)
        if n==0:time.sleep(60)
    sys.exit('האתר לא זמין')
cars=json.loads(get('https://www.bcars.co.il/wp-json/bx/v1/zero'))['cars']
S=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'stages.json'),encoding='utf8'))['stages']
FIN={'מטאלי','מטאלית','מטלי','מטל','מטאל','פנינה','שנהב'}   # כמו bx_zero_tone באתר
def tone(c):
    w=c.split();return ' '.join(x for x in w if x not in FIN) or ' '.join(w)
out=[];seen=set()
for c in cars:
    if c['stage']:continue
    k=(c['make'],c['model'],c['year'],tone(c['color']),c['fuel'])
    if k in seen:continue
    seen.add(k)
    m=next((s for s in S if (s['make'],s['model'],str(s['year']),tone(s['color']))==k[:4] and s['fuel'] in c['fuel']),None)
    c['state']='חדש' if not m else 'מחכה לאישור' if not m['ok'] else 'אושר, האתר ימשוך בשעה הקרובה'
    if m:c['id']=m['id']
    else:
        c['approved_same_model']=[s['id'] for s in S if s['ok'] and (s['make'],s['model'],str(s['year']))==k[:3] and s['fuel'] in c['fuel']]   # לא ריק = סעיף 4, עולה בלי אישור
        time.sleep(3);h=get(c['link']);i=h.find('mySwiper2');g=h[i:h.find('mySwiper"',i)] if i>0 else ''
        c['photos']=list(dict.fromkeys(re.findall(r'https://www\.bcars\.co\.il/wp-content/uploads/[^"\'\s)]+?\.(?:jpe?g|png|webp)',g)))
    out.append(c)
print(json.dumps({'zero_cars':len(cars),'todo':out},ensure_ascii=False,indent=1))
