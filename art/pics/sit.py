import numpy as np, body as B
from scipy.spatial.transform import Rotation as R
L=B.leg(); ANK=B.HEAD['foot.L']
RY=np.array([[0,0,1],[0,1,0],[-1,0,0]],float)      # shin across the lap: knee at his left, toes away, inner side up
def world(p): return (np.asarray(p)-ANK)@RY.T
M0=np.eye(4); M0[:3,:3]=RY; M0[:3,3]=-RY@ANK
DORSI=R.from_rotvec([np.radians(8),0,0]).as_matrix()
def foot(rot=None,extra=None):
    V=L.pose({'foot.L':(rot if rot is not None else np.eye(3))},None)
    if extra: V=extra(V)
    return V@RY.T+M0[:3,3]
