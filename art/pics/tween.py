"""In-between frames from two drawn ones: dense optical flow both ways, then blend. Works on see-through pictures."""
import cv2, numpy as np
_d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); _d.setFinestScale(0); _d.setUseSpatialPropagation(True); _d.setVariationalRefinementIterations(8)
def load(p): return cv2.imread(p,cv2.IMREAD_UNCHANGED)
def pre(im): a=im[...,3:].astype('f')/255; return np.dstack([im[...,:3].astype('f')*a,im[...,3].astype('f')])
def un(p): a=np.clip(p[...,3:],0,255); c=np.where(a>.5,p[...,:3]*255/np.maximum(a,1e-3),0); return np.dstack([c,a]).round().clip(0,255).astype('u1')
def grey(p,bg=(229,235,231)): a=p[...,3:]/255; g=p[...,:3]+(1-a)*np.array(bg,'f'); return cv2.createCLAHE(3.,(8,8)).apply(cv2.cvtColor(g.clip(0,255).astype('u1'),cv2.COLOR_BGR2GRAY))
def mid(A,B,ts=(.5,)):
    a,b=pre(A),pre(B); ga,gb=grey(a),grey(b); f=_d.calc(ga,gb,None); r=_d.calc(gb,ga,None); h,w=ga.shape; X,Y=np.meshgrid(np.arange(w,dtype='f'),np.arange(h,dtype='f')); o=[]
    for t in ts:
        # where each in-between pixel came from in either picture
        fa=cv2.remap(f,X-f[...,0]*t,Y-f[...,1]*t,cv2.INTER_LINEAR); fb=cv2.remap(r,X-r[...,0]*(1-t),Y-r[...,1]*(1-t),cv2.INTER_LINEAR); wa=cv2.remap(a,X-fa[...,0]*t,Y-fa[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); wb=cv2.remap(b,X-fb[...,0]*(1-t),Y-fb[...,1]*(1-t),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); o.append(un(wa*(1-t)+wb*t))
    return o
