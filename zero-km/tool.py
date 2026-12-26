"""כלי הבמות של רכבי 0 ק"מ.
python zero-km/tool.py fit spec.json      גוזר, מכווץ ומניח 4 תמונות שקופות על הקנבס, ומדפיס נקודות בקואורדינטות של הבמה
python zero-km/tool.py preview <id> [q1.jpg side.jpg q2.jpg rear.jpg]   לוח תצוגה לאישור, עם צילומי המקור מתחת לכל תמונה
python zero-km/tool.py check <id>         בדיקת שלמות לפני דחיפה
spec: {"id":"...","views":{"q1":{"src":"q1.png","plate":[[x,y]*4],"points":{"lampL":[x,y]}},"side":{...},...}}
plate = ארבע פינות לוחית הרישוי בתמונת המקור (שמאל-למעלה, ימין-למעלה, ימין-למטה, שמאל-למטה), ובמקומה נכנס הלוגו."""
import sys,json,os,re
import numpy as np
from PIL import Image,ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__));W,H,FLOOR=1620,780,750;V=['q1','side','q2','rear'];MAXH={'q1':700,'side':620,'q2':645,'rear':610}
def fit(p):
    import cv2
    S=json.load(open(p,encoding='utf8'));base=os.path.dirname(os.path.abspath(p));out=os.path.join(HERE,S['id']);os.makedirs(out,exist_ok=True)
    L=Image.open(os.path.join(HERE,'logo.png')).convert('RGBA');rows=np.where((np.asarray(L)[...,3]>40).any(1))[0]
    cuts=[c for c in np.split(rows,np.where(np.diff(rows)>6)[0]+1) if len(c)>60];ic,wd=[(lambda q:q.crop(q.getbbox()))(L.crop((0,int(c[0]),L.width,int(c[-1])+1))) for c in cuts[:2]]
    P=Image.new('RGBA',(1100,250),(255,255,255,0));a=wd.copy();a.thumbnail((616,125));b=ic.copy();b.thumbnail((330,150));x=(1100-a.width-b.width-44)//2
    P.alpha_composite(b,(x,(250-b.height)//2));P.alpha_composite(a,(x+b.width+44,(250-a.height)//2));P=np.asarray(P).astype(np.float32).copy();P[...,:3]*=P[...,3:]/255
    for n in V:
        v=S['views'][n];im=np.asarray(Image.open(os.path.join(base,v['src'])).convert('RGBA')).astype(np.float32).copy()
        if im[...,3].min()>250:sys.exit(n+': אין רקע שקוף')
        if v.get('plate'):
            M=cv2.getPerspectiveTransform(np.float32([[0,0],[1100,0],[1100,250],[0,250]]),np.float32(v['plate']));q=cv2.warpPerspective(cv2.GaussianBlur(P,(0,0),1.2),M,(im.shape[1],im.shape[0]),flags=cv2.INTER_AREA);al=q[...,3:]/255;im[...,:3]=im[...,:3]*(1-al)+q[...,:3]
        ys,xs=np.where(im[...,3]>200);x0,x1,y0,y1=int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max());s=min(MAXH[n]/(y1-y0),1580/(x1-x0))
        M=np.float32([[s,0,W/2-s*(x0+x1)/2],[0,s,FLOOR-s*y1]]);im[...,:3]*=im[...,3:]/255
        o=cv2.warpAffine(cv2.GaussianBlur(im,(0,0),max(.3,.5/s)),M,(W,H));al=o[...,3:];o[...,:3]=np.where(al>0,o[...,:3]*255/np.maximum(al,1e-3),0);o=np.clip(o,0,255).astype('uint8')
        Image.fromarray(o,'RGBA').save(os.path.join(out,n+'.webp'),quality=86,method=6,alpha_quality=90)
        t=lambda q:[round(float(M[0]@np.float32([*q,1]))*2/3,1),round(float(M[1]@np.float32([*q,1]))*2/3,1)]
        print(n,json.dumps({k:t(q) for k,q in v.get('points',{}).items()}))
        if n=='side':
            c=cv2.HoughCircles(cv2.cvtColor(o[...,:3],cv2.COLOR_RGB2GRAY),cv2.HOUGH_GRADIENT,1,600,param1=120,param2=40,minRadius=60,maxRadius=135);print('עיגולי גלגלים (x,y,r):',None if c is None else [[round(float(k)*2/3,1) for k in q] for q in c[0][:4]])
def get(i):return next(s for s in json.load(open(os.path.join(HERE,'stages.json'),encoding='utf8'))['stages'] if s['id']==i)
def preview(i,src):
    S=get(i);w,h=810,450;R=Image.new('RGB',(w*2,(h+(420 if src else 0))*2),'#ffffff')
    for k,v in enumerate(S['views']):
        c=Image.new('RGBA',(1080,600),'#006E44');d=ImageDraw.Draw(c);d.ellipse((12,418,1068,582),fill='#00543A',outline='#FCB216',width=5)
        c.alpha_composite(Image.open(os.path.join(HERE,v['img'])).convert('RGBA').resize((1080,520)),(0,30));d=ImageDraw.Draw(c)
        for x,y,r,*e in v.get('wheels',[]):e=e[0] if e else r;d.ellipse((x-r,y+30-e,x+r,y+30+e),outline='#FCB216',width=3)
        if v.get('at'):x,y,a=v['at'];sk=np.tan(np.radians(a));d.line([(x-12,y-12-12*sk),(x+216,y-12+216*sk),(x+216,y+46+216*sk),(x-12,y+46-12*sk),(x-12,y-12-12*sk)],fill='#FCB216',width=5)
        if v.get('d'):
            n=[];cur=[0,0]
            for op,a in re.findall(r'([MLHVQ])([0-9 .,-]*)',v['d']):
                a=[float(q) for q in re.findall(r'-?[0-9.]+',a)]
                if op=='H':cur=[a[-1],cur[1]]
                elif op=='V':cur=[cur[0],a[-1]]
                else:cur=a[-2:]
                n.append(tuple(cur))
            d.line(n+n[:1],fill='#FCB216',width=6)
        x,y=(k%2)*w,(k//2)*(h+(420 if src else 0));R.paste(c.convert('RGB').resize((w,h)),(x,y))
        if src:
            q=Image.open(src[k]).convert('RGB');q.thumbnail((w,420));R.paste(q,(x+(w-q.width)//2,y+h))
    R.save(os.path.join(HERE,i,'preview.jpg'),quality=85);print('נוצר',os.path.join('zero-km',i,'preview.jpg'),R.size)
def check(i):
    S=get(i);bad=[k for k in('make','model','year','color','src') if not S.get(k)]
    if len(S['views'])!=4:bad.append('views')
    for v in S['views']:
        bad+=[v.get('img','?')+':'+k for k in('alt','tab','label','num','unit','text') if not v.get(k)]
        if not re.fullmatch(r'\d+(\.\d+)?',str(v.get('num',''))):bad.append('num')
        im=Image.open(os.path.join(HERE,v['img']));a=np.asarray(im.convert('RGBA'))[...,3]
        if im.size!=(W,H) or a.min()>5 or not .15<(a>200).mean()<.85:bad.append(v['img']+': גודל או שקיפות')
        if v.get('fx')=='road' and len(v.get('wheels',[]))!=2:bad.append('wheels')
        if v.get('fx')=='outline' and not re.fullmatch(r'[MLHVQCZ0-9 .,\-]{5,600}',v.get('d','')):bad.append('d')
    print('חסר או שגוי: '+', '.join(bad) if bad else 'תקין');sys.exit(bool(bad))
if __name__=='__main__':
    c,a=sys.argv[1],sys.argv[2:]
    fit(a[0]) if c=='fit' else preview(a[0],a[1:5]) if c=='preview' else check(a[0])
