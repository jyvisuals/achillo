"""app/loops.json + sheets -> the app's src/pics. python3 toapp.py"""
import json, os, shutil, math, sys; sys.path.insert(0,'/home/claude/foot'); os.chdir('/home/claude/foot')
D='/home/claude/achillo/app/src/pics'; J=json.load(open('app/loops.json')); os.makedirs(D,exist_ok=True); P={}; tot=0
STILL=dict(dance=0,subtalar=8,midfoot=8,cuboid=14,tiptoe=18,balance=10)
from pack3 import ALL
for k in ALL:
    if k not in J: print('waiting for',k); continue
    m=J[k]; x,y,w,h,c=m['m'][:5]; sx=m['s']; p=dict(n=m['n'],w=m['w'],h=m['h'],still=STILL.get(k,m['n']-1),s=sx+(sx[2:4] if len(sx)==5 else []),m=m['m']+(m['m'][2:4] if len(m['m'])==5 else []),r=[x,y,w,h,c,w//2,h//2])
    if 'f' in m: a,b,fw,fh,fc=m['f'][:5]; X,Y=m['w']/m['fs'][0],m['h']/m['fs'][1]; p['f']=[round(v,2) for v in (a*X,b*Y,fw*X,fh*Y)]+m['f'][4:]  # the shadow was drawn at its own size
    for l in 'smbrf':
        f=f'app/{k}-{l}.avif'
        if l=='f' and 'f' not in m: continue
        shutil.copyfile(f,f'{D}/{k}-{l}.avif'); tot+=os.path.getsize(f); b=p['m' if l=='b' else l]; g=b[7]*2 if len(b)>7 else 0; W,H=b[4]*(b[5]+g),-(-m['n']//b[4])*(b[6]+g)
        if W*H>8.8e6 or max(W,H)>4096: print('  big sheet',k,l,W,'x',H,'%.1f MP'%(W*H/1e6))
    P[k]=p
json.dump(P,open(f'{D}/pics.json','w'),separators=(',',':')); print(len(P),'pictures',tot//1024,'KB')
