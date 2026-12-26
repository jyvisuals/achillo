"""Intel Open Image Denoise, the copy that ships with bpy, called directly: used to clean the see-through amount of the glass."""
import ctypes as C, numpy as np, os, bpy
_L=C.CDLL(os.path.join(os.path.dirname(bpy.__file__),'lib','libOpenImageDenoise.so.2')) if os.path.exists(os.path.join(os.path.dirname(bpy.__file__),'lib','libOpenImageDenoise.so.2')) else C.CDLL('/usr/local/lib/python3.13/dist-packages/bpy/lib/libOpenImageDenoise.so.2')
P,S,I=C.c_void_p,C.c_size_t,C.c_int
for n,r,a in (('oidnNewDevice',P,[I]),('oidnCommitDevice',None,[P]),('oidnNewFilter',P,[P,C.c_char_p]),('oidnSetSharedFilterImage',None,[P,C.c_char_p,P,I,S,S,S,S,S]),('oidnSetFilterBool',None,[P,C.c_char_p,C.c_bool]),('oidnCommitFilter',None,[P]),('oidnExecuteFilter',None,[P]),('oidnReleaseFilter',None,[P]),('oidnGetDeviceError',I,[P,C.POINTER(C.c_char_p)]),('oidnSetDeviceInt',None,[P,C.c_char_p,I])): f=getattr(_L,n); f.restype=r; f.argtypes=a
_dev=None
def clean(img,albedo=None):
    """img HxWx3 float32 0..1 -> denoised; albedo: noise-free picture whose edges to respect"""
    global _dev
    if _dev is None: _dev=_L.oidnNewDevice(1); _L.oidnCommitDevice(_dev)
    h,w=img.shape[:2]; a=np.ascontiguousarray(img,np.float32); o=np.empty_like(a); f=_L.oidnNewFilter(_dev,b'RT'); s=lambda n,b:_L.oidnSetSharedFilterImage(f,n,b.ctypes.data_as(P),3,w,h,0,0,0); s(b'color',a); s(b'output',o); al=None
    if albedo is not None: al=np.ascontiguousarray(np.clip(albedo,0,1),np.float32); s(b'albedo',al); nm=np.zeros_like(al); nm[...,2]=1; s(b'normal',nm); _L.oidnSetFilterBool(f,b'cleanAux',True)
    _L.oidnSetFilterBool(f,b'srgb',True); _L.oidnCommitFilter(f); _L.oidnExecuteFilter(f); e=C.c_char_p(); 
    if _L.oidnGetDeviceError(_dev,C.byref(e)): raise RuntimeError(e.value)
    _L.oidnReleaseFilter(f); return o
