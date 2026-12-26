import sys
from PIL import Image
o,n=sys.argv[1],int(sys.argv[2]); P=sys.argv[3:]; W=Image.new('RGB',(n*720,-(-len(P)//n)*720),(231,235,229))
for i,p in enumerate(P): t=Image.open(p).convert("RGBA"); t=t.resize((720,int(720*t.height/t.width))); W.paste(t,(i%n*720,i//n*720),t)
W.save(o)
