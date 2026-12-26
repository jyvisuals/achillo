"""how much of a neighbouring cell shows at a cell's own edge: alpha found where the drawing has none. python3 chk/leak.py"""
import sys,os,json,numpy as np,pickle; sys.path.insert(0,'/home/claude/foot'); os.chdir('/home/claude/foot')
from PIL import Image
J=json.load(open('app/loops.json'))
for k,m in J.items():
    d=pickle.load(open(f'/tmp/cx/{k}.pkl','rb')); r=[]
    for l,b in (('s',m['s']),('m',m['m']),('b',m['m']),('f',m.get('f'))):
        if not b: continue
        W=np.asarray(Image.open(f'app/{k}-{l}.avif').convert('RGBA'))[...,3].astype(int); w,h=b[2:4]; g=b[7] if len(b)>7 else 0
        if len(b)>5: w,h=b[5:7]
        c=b[4]; q=[0,0,0,0]; x,y=b[:2]
        for i in range(m['n']):
            a=W[(i//c)*(h+2*g)+g:(i//c)*(h+2*g)+g+h,(i%c)*(w+2*g)+g:(i%c)*(w+2*g)+g+w]
            if (w,h)!=tuple(b[2:4]): t=np.zeros_like(a)
            else: t=d[l.upper()][i][y:y+h,x:x+w,3].astype(int)
            for n,(A,T) in enumerate(((a[0],t[0]),(a[-1],t[-1]),(a[:,0],t[:,0]),(a[:,-1],t[:,-1]))):
                z=T==0
                if z.any(): q[n]=max(q[n],int(np.percentile(A[z],95)))
        r.append(l+' '+'/'.join(map(str,q)))
    print(k,'top/bottom/left/right:','  '.join(r))
