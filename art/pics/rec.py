"""python3 rec.py <sha256 prefix>=<url> ...   remembers where each packed sheet was uploaded"""
import sys, json, hashlib, glob, os
f='sheets/urls.json'; U=json.load(open(f)) if os.path.exists(f) else {}; H={hashlib.sha256(open(p,'rb').read()).hexdigest():os.path.basename(p)[:-5] for p in glob.glob('sheets/*.webp')}
for a in sys.argv[1:]:
    h,u=a.split('='); m=[n for k,n in H.items() if k.startswith(h)]; assert len(m)==1,(h,m); U[m[0]]=u if u.startswith('/') else '/_blob/'+u
json.dump(U,open(f,'w'),indent=0); print(len(U),'sheets known')
