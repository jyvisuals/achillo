"""Local dev test of the layered loop: python3 chk/stack.py id,id t1:see,t2:see,...  (seconds on the CSS clock : how far under the skin 0..2)"""
import sys, re, json, subprocess; sys.path.insert(0,'/home/claude/foot')
import board as B
ids=sys.argv[1].split(','); ts=[tuple(map(float,x.split(':'))) for x in sys.argv[2].split(',')]; css=[]; dv=[]
inv={v:k for k,v in B.U.items()}
for i in ids:
    e=[x for x in B.X if x[0]==i][0]; s,T,Z=B.css(e); s=re.sub(r'url\((/_blob/[0-9a-f]+)\)',lambda m:f'url(file:///home/claude/foot/sheets/{inv[m[1]]}.webp)',s); css.append(s); dv.append(f'<div class="stack x-{i}"><div class="F"></div><div class="B"></div><div class="M"></div><div class="S"></div></div>'); print(i,'rep %.0f ms'%T)
open('tmpjs/stack.html','w').write('<style>body{margin:0;background:#e7ebe5;display:flex;flex-wrap:wrap}.stack{position:relative;width:390px;height:360px;overflow:hidden}.stack>*{position:absolute;inset:0;background-repeat:no-repeat}'+'\n'.join(css)+'</style>'+''.join(dv))
js="""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});const p=await b.newPage({viewport:{width:%d,height:%d},deviceScaleFactor:1});await p.goto('file:///home/claude/foot/tmpjs/stack.html');await p.waitForTimeout(1500);const T=%s;for(let i=0;i<T.length;i++){await p.evaluate(t=>{document.getAnimations().forEach(a=>{a.pause();a.currentTime=t[0]*1000;});const v=t[1],q=(k,o)=>document.querySelectorAll('.'+k).forEach(e=>e.style.opacity=o),l=Math.min(1,v/.04);q('S',Math.max(0,1-v));q('M',v<=1?l:2-v);q('B',l);},T[i]);await p.waitForTimeout(250);await p.screenshot({path:'/tmp/st-'+i+'.png'});}await b.close();})();"""%(390*min(5,len(ids)),360*-(-len(ids)//5),json.dumps(ts))
open('tmpjs/stack.js','w').write(js); subprocess.run(['node','tmpjs/stack.js'],env={**__import__('os').environ,'NODE_PATH':'/home/claude/.npm-global/lib/node_modules/@playwright/mcp/node_modules'},stderr=subprocess.DEVNULL)
from PIL import Image
I=[Image.open(f'/tmp/st-{i}.png') for i in range(len(ts))]; H=I[0].height; W=Image.new('RGB',(I[0].width,H*len(I))); [W.paste(a,(0,H*k)) for k,a in enumerate(I)]; W.save('/tmp/st.png'); print(W.size)
