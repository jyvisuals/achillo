"""frames -> looping webp (transparent, so it sits on the light or dark screen), with amber direction arrows drawn on"""
import cairocffi as C, numpy as np, math, os, sys
from PIL import Image
AMB=(0xc4/255,0x7a/255,0x1c/255)
def arrows(size,path,wid=10,head=24,halo=False,scale=1.,one=False):
    """double-headed arrow through a list of points"""
    P=np.array(path,float); size=int(round(size*scale)); s=C.ImageSurface(C.FORMAT_ARGB32,size,size); c=C.Context(s); c.scale(scale,scale); c.set_line_join(C.LINE_JOIN_ROUND); c.set_line_cap(C.LINE_CAP_ROUND)
    def ends():
        for e,f in ((P[-1],P[-5]),) if one else ((P[0],P[4]),(P[-1],P[-5])):
            d=(e-f)/np.linalg.norm(e-f); n=np.array([-d[1],d[0]]); t=e+d*head*.62; yield t,e-d*head*.38+n*head*.56,e-d*head*.38-n*head*.56
    def draw():
        c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.stroke()
        for t,a,b in ends(): c.move_to(*t); c.line_to(*a); c.line_to(*b); c.close_path(); c.fill_preserve(); c.stroke()
    if halo:
        c.push_group(); c.set_source_rgb(.97,.98,.96); c.set_line_width(wid+6); draw(); c.pop_group_to_source(); c.paint_with_alpha(.80)
    c.set_source_rgb(*AMB); c.set_line_width(wid); c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.stroke(); c.set_line_width(4)
    for t,a,b in ends(): c.move_to(*t); c.line_to(*a); c.line_to(*b); c.close_path(); c.fill_preserve(); c.stroke()
    b=np.frombuffer(bytes(s.get_data()),np.uint8).reshape(size,size,4).astype(float); al=b[...,3:]; rgb=np.where(al>0,b[...,2::-1]*255/np.maximum(al,1),0)
    return Image.fromarray(np.concatenate([rgb,al],2).clip(0,255).astype(np.uint8),'RGBA')
def arc(cx,cy,rx,ry,a0,a1,tilt=0,n=60):
    t=np.radians(np.linspace(a0,a1,n)); x,y=rx*np.cos(t),ry*np.sin(t); k=math.radians(tilt); return np.stack([cx+x*math.cos(k)-y*math.sin(k),cy+x*math.sin(k)+y*math.cos(k)],1)
def line(x0,y0,x1,y1,n=30): return np.stack([np.linspace(x0,x1,n),np.linspace(y0,y1,n)],1)
ROCK=arc(262,338,60,84,126,234); TWIST=arc(583,272,29,78,-106,108,-25); GLIDE=line(512,146,572,184); PUSH=line(196,408,296,392); POINT=arc(520,330,98,120,-26,20)
def ease(n,T):
    b=[math.asin(-1+2*i/(n-1)) for i in range(n)]; e=[-math.pi/2]+[(b[i]+b[i+1])/2 for i in range(n-1)]+[math.pi/2]; return [round((e[i+1]-e[i])/math.pi*T) for i in range(n)]
def on(im,ov): im=im.convert('RGBA'); return Image.alpha_composite(im,ov) if ov else im
if __name__=='__main__':
    os.makedirs('pk',exist_ok=True)
    for k,src,T in (('subtalar','fin3/heel',1500),('midfoot','fin3/midfoot',1500),('cuboid','fin3/cuboid',1200)):
        if len(sys.argv)>1 and k not in sys.argv[1:]: continue
        sets=dict(subtalar=[(ROCK,17,True)],midfoot=[(TWIST,17,False),(GLIDE,11,False)],cuboid=[(None,15,False)])[k]; fr=[]; s=[]
        for p,n,ha in sets:
            o=len(fr); ov=arrows(640,p,wid=11 if ha else 10,halo=ha,scale=720/640) if p is not None else None; fr+=[on(Image.open(f'{src}/{o+i:02d}.png'),ov) for i in range(n)]; d=ease(n,T if n>12 else T*.9); up=[(o+i,d[i]) for i in range(n)]; dn=up[::-1]; c=n//2
            s+=(up[c:]+dn+up[:c])*2 if k!='cuboid' else up+dn      # starts and ends in the middle, so sets join smoothly
        m=[]
        for f,t in s:
            if m and m[-1][0]==f: m[-1]=(f,m[-1][1]+t)
            else: m.append((f,t))
        fr[m[0][0]].save(f'pk/{k}.webp',save_all=True,append_images=[fr[f] for f,_ in m[1:]],duration=[t for _,t in m],loop=0,quality=80,method=4,alpha_quality=90)
        fr[14 if k=='cuboid' else 8].save(f'pk/{k}-still.webp',quality=86)
        print(k,len(m),'frames',sum(t for _,t in m)/1000,'s',os.path.getsize(f'pk/{k}.webp')//1024,'KB')
