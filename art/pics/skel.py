"""Real left-foot skeleton (BodyParts3D, CC BY 4.0), used to check where the hands land."""
import numpy as np, struct, os
D='/home/claude/bones/bp/assets/BodyParts3D_data/stl/'
ID=dict(tibia=24478,fibula=24481,talus=24483,calcaneus=24498,navicular=24501,cuboid=24529,cun1=24522,cun2=24524,cun3=24526,mt1=24508,mt2=24510,mt3=24512,mt4=24514,mt5=24516,
 achilles=264844,tibpost=65019,fhl=65015,fdl=65017,perlong=22553,perbrev=22555,pp1=43254,dp1=32651,pp2=32635,pp3=32637,pp4=32639,pp5=32641,mp2=32643,mp3=32645,mp4=32647,mp5=230988,dp2=32653,dp3=32655,dp4=32657,dp5=32659)
def stl(i):
    b=open(D+f'FMA{i}.stl','rb').read(); n=struct.unpack('<I',b[80:84])[0]; a=np.frombuffer(b[84:84+50*n],np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])); return a['v'].astype(float)
def load(name): return stl(ID[name])/1000.
