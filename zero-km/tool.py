"""כלי הבמות של רכבי 0 ק"מ.
python zero-km/tool.py fit spec.json      גוזר, מכווץ ומניח 4 תמונות שקופות על הקנבס, ומדפיס נקודות בקואורדינטות של הבמה
python zero-km/tool.py preview <id> [q1.jpg side.jpg q2.jpg rear.jpg]   לוח תצוגה לאישור, עם צילומי המקור מתחת לכל תמונה
python zero-km/tool.py cover <id>         תמונת השער (1600x1200) מתוך q1.webp: הראשונה בכרטיס ובגלריה. fit מריץ את זה לבד
python zero-km/tool.py recolor <id חדש> <R,G,B> <id מאושר> <id מאושר> [...]   צבע נוסף לאותו דגם, בחישוב מהתמונות המאושרות ובלי AI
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
    cover(S['id'])
def cover(i):
    # תמונת השער: התמונה הראשונה בכרטיס ובגלריה. נבנית מ-q1.webp, אין צורך ביצירת תמונה נוספת
    import cv2
    src,dst=os.path.join(HERE,i,'q1.webp'),os.path.join(HERE,i,'cover.webp')
    W,H=1600,1200;yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    def grad(r,st):
        r=np.clip(r,0,1)[...,None];o=np.zeros((H,W,3),np.float32);p=[a for a,_ in st]
        for i in range(3):o[...,i]=np.interp(r[...,0],p,[c[i] for _,c in st])
        return o
    wall=grad(np.hypot((xx-800)/1150,(yy-560)/800),[(0,(30,160,106)),(.42,(0,116,72)),(1,(0,52,34))])
    fl=grad(np.hypot((xx-800)/1150,(yy-1010)/420),[(0,(6,112,74)),(.5,(0,78,51)),(1,(0,38,25))])
    k=np.clip((yy-812)/46,0,1);k=(k*k*(3-2*k))[...,None];im=wall*(1-k)+fl*k
    S=2;gold=np.float32([252,178,22])
    def line(f,w,blur,al):
        nonlocal im
        m=np.zeros((H*S,W*S),np.uint8);f(m,w*S);m=cv2.resize(m,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
        if blur:m=cv2.GaussianBlur(m,(0,0),blur);m/=max(m.max(),1e-3)
        m=(m*al)[...,None];im=im*(1-m)+gold*m
    roof=lambda m,w:cv2.polylines(m,[np.int32([[S*150,S*620],[S*800,S*236],[S*1450,S*620]])],False,255,int(w),cv2.LINE_AA)
    line(roof,16,34,.34);line(roof,11,0,1)
    disc=np.clip(1.02-np.hypot((xx-800)/742,(yy-985)/138),0,.03)[...,None]/.03;im=im*(1-disc*.55)+np.float32([0,60,40])*disc*.55
    rim=lambda m,w:cv2.ellipse(m,(S*800,S*985),(S*742,S*138),0,0,360,255,int(w),cv2.LINE_AA)
    line(rim,8,16,.30);line(rim,6,0,1)
    c=np.asarray(Image.open(src).convert('RGBA')).astype(np.float32);a=c[...,3];ys,xs=np.where(a>200);c=c[ys.min()-4:ys.max()+5,xs.min()-4:xs.max()+5]
    s=1236/(c.shape[1]-8);c[...,:3]*=c[...,3:]/255
    if s<.9:c=cv2.GaussianBlur(c,(0,0),.42/s)
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LINEAR);h,w=c.shape[:2];x0=(W-w)//2;y0=1052-h;A=c[...,3]/255
    bot=np.array([np.where(A[:,i]>.6)[0].max() if (A[:,i]>.6).any() else -1 for i in range(w)])
    hard=np.zeros((H,W),np.float32);soft=np.zeros((H,W),np.float32);ok=np.where(bot>0)[0]
    hull=cv2.convexHull(np.int32([[i,bot[i]] for i in ok])).reshape(-1,2)
    m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[hull+[x0,y0]],255)          # הרצפה שמתחת לרכב: בין הגלגלים
    for i in ok:
        m[:y0+max(0,bot[i]-26),x0+i]=0
        if m[min(H-1,y0+bot[i]+16),x0+i]==0:hard[y0+bot[i]-9:y0+bot[i]+5,x0+i]=1   # נקודות המגע של הצמיגים
    soft=m.astype(np.float32)/255
    sh=np.clip(cv2.GaussianBlur(soft,(0,0),9)*.72+cv2.GaussianBlur(soft,(0,0),30)*.35+cv2.GaussianBlur(hard,(0,0),6)*.8,0,.93)[...,None];im=im*(1-sh)+np.float32([0,16,10])*sh
    r=im[y0:y0+h,x0:x0+w];im[y0:y0+h,x0:x0+w]=r*(1-c[...,3:]/255)+c[...,:3]
    im+=np.random.default_rng(1).normal(0,1.1,(H,W,1))
    Image.fromarray(np.clip(im,0,255).astype('uint8')).save(dst,quality=86,method=6);print('נוצר',dst)
LUM=np.float32([.299,.587,.114])
def recolor(new,rgb,ids):
    """מה שמשתנה בין הבמות המאושרות הוא הצבע, וכל השאר זהה. לכן אפשר לחשב כל צבע ביניהן בלי לצייר את הרכב מחדש"""
    import cv2
    c=np.float32([float(q) for q in rgb.split(',')]);L=float(c@LUM);out=os.path.join(HERE,new);os.makedirs(out,exist_ok=True)
    for n in V:
        A=[np.asarray(Image.open(os.path.join(HERE,i,n+'.webp')).convert('RGBA')).astype(np.float32) for i in ids]
        a0=A[0][...,3]>200
        for a,i in zip(A,ids):
            o=((a[...,3]>200)&a0).sum()/((a[...,3]>200)|a0).sum()
            if o<.985:sys.exit(f'{n}: המתאר של {i} שונה ({o:.3f}), אי אפשר לחשב צבע')
        Y=[a[...,:3]@LUM for a in A];d=cv2.GaussianBlur(np.max(Y,0)-np.min(Y,0),(0,0),1.2)
        hi_=cv2.GaussianBlur(np.max(Y,0),(0,0),1.2);full=np.percentile(d[a0],97);pm=np.clip((d-.06*full)/(.14*full),0,1)*np.clip((d/np.maximum(hi_,12)-.50)/.16,0,1)*a0     # איפה יש צבע רכב
        big=pm>.9;key=[float(np.median(y[big])) for y in Y];o=np.argsort(key);key=[key[k] for k in o];A=[A[k] for k in o];Y=[Y[k] for k in o]
        if key[-1]-key[0]<90:sys.exit('צריך במה מאושרת בהירה ובמה מאושרת כהה')
        t=min(max(L,key[0]),key[-1]);k=min(int(np.searchsorted(key,t,side='right'))-1,len(key)-2);w=(t-key[k])/(key[k+1]-key[k])
        y=Y[k]*(1-w)+Y[k+1]*w
        rest=A[k][...,:3]*(1-w)+A[k+1][...,:3]*w
        tint=c/max(L,1);hi=np.clip((y-max(L,60)*1.35)/(255-max(L,60)*1.35+1),0,1)[...,None]      # הברק נשאר לבן
        paint=y[...,None]*(tint*(1-hi)+hi);p=pm[...,None]
        o=A[k].copy();o[...,:3]=rest*(1-p)+paint*p
        Image.fromarray(np.clip(o,0,255).astype('uint8'),'RGBA').save(os.path.join(out,n+'.webp'),quality=86,method=6,alpha_quality=90)
        print(n,'גוון חציוני',np.median(o[big][:,:3],0).round().tolist(),'מבוקש',c.tolist())
    cover(new)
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
    c=os.path.join(HERE,i,'cover.webp')
    if S.get('cover')!=i+'/cover.webp' or not os.path.exists(c) or Image.open(c).size!=(1600,1200):bad.append('cover: להריץ tool.py cover ולרשום "cover": "'+i+'/cover.webp"')
    print('חסר או שגוי: '+', '.join(bad) if bad else 'תקין');sys.exit(bool(bad))
if __name__=='__main__':
    c,a=sys.argv[1],sys.argv[2:]
    fit(a[0]) if c=='fit' else preview(a[0],a[1:5]) if c=='preview' else cover(a[0]) if c=='cover' else recolor(a[0],a[1],a[2:]) if c=='recolor' else check(a[0])
