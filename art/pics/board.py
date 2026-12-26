"""Everything the mockup shows, from the packed sheets. python3 board.py  -> mock/project/Main.dc.html, All.dc.html, canvas.json (needs sheets/urls.json from the uploads)"""
import json, os, math, html
from pack2 import grid
U=json.load(open('sheets/urls.json')) if os.path.exists('sheets/urls.json') else {}
MO,ST,OF='Morning mobility','Strength night','Off night'
# id, sheets, session, place, of, sets, name, cues (dot, text), next, reps, phases [(label, seconds)], alt, what lights up
X=[
 ('pump','pump',MO,1,10,1,'Ankle pumps',[('','Knee straight. Strap behind the lower calf, never the ball of the foot.'),('','Point slowly, then back to flat. No further.')],'Scar massage',20,[('Point',2),('Back',2)],'Lying down with the left leg straight up and a strap behind the lower calf. The foot points slowly, then comes back to flat.','Calf, then front of the shin'),
 ('dance','dance',MO,3,10,1,'Seated ankle dance',[('','Roll slowly round the foot: heel up, outside edge, toes up, inside edge.'),('','Stretch stays at 2 to 3 out of 10.')],'Subtalar mobilization',30,[('Around',4)],'Seated with the left foot on the floor, rolling slowly round it: heel up, outside edge, toes up, inside edge.','Each side of the ankle in turn'),
 ('subtalar','subtalar',MO,4,10,1,'Subtalar mobilization',[('hold','Hold the leg still, just above the ankle.'),('move','Cup the heel bone and rock it side to side. Small and easy, no pain.')],'Midfoot mobilization',0,[('',90)],'Left ankle resting on the right knee, seen from the sole. The left hand holds the leg still just above the ankle bones. The right hand cups the heel bone and rocks it in and out.','Heel bone, rocking under the ankle'),
 ('midfoot','midfoot',MO,5,10,1,'Midfoot mobilization',[('hold','Hold the heel and ankle still.'),('move','Twist the front of the foot in and out, then glide it up and down. Small, no pain.')],'Cuboid self-mobilization',0,[('',60)],'Left ankle resting on the right knee. The left hand keeps the heel bone still. The right hand wraps the middle of the foot, twists it in and out, then glides it up and down.','Midfoot bones, against a still heel bone'),
 ('cuboid','cuboid',MO,6,10,1,'Cuboid self-mobilization',[('move','Thumb on the sole, just behind the bony bump on the outer edge.'),('press','Press up while you gently point and relax the foot. No pain.')],'Knee-to-wall stretch',0,[('',60)],'The sole of the left foot, ankle on the right knee. The right thumb presses up under the cuboid as the foot points. The left hand steadies the leg.','Cuboid, under the thumb'),
 ('kneewall','kneewall',MO,7,10,1,'Knee-to-wall stretch',[('','Hands on the wall, left heel flat. Knee toward the wall.'),('','Gentle stretch, never sharp at the repair.')],'Dorsiflexion glide',15,[('Knee in',2),('Hold',5),('Back',2)],'Standing facing a wall, left foot forward and flat in a sneaker. The left knee eases toward the wall, holds, and eases back.','Calf and Achilles, stretching'),
 ('pfpa','pfpa',MO,9,10,1,'Plantarflexion mobilization',[('hold','Hold the shin still.'),('move','Point the foot and ease the heel bone forward. Stay off the tendon.')],'Balance with clock reach',0,[('',60)],'Left ankle resting on the right knee. The left hand holds the shin still. The right hand cups the back of the heel bone and eases it forward as the foot points.','Heel bone, sliding forward'),
 ('balance','balance',MO,10,10,1,'Balance with clock reach, left',[('','Fingertips on the counter. Stay tall on the left foot.'),('','Reach the right foot out, tap lightly, come back.')],'',10,[('Reach',2),('Center',2)],'Standing on the left foot. The right foot taps the front, side and back points of a clock on the floor, coming back to the middle each time.','Both sides of the shin, keeping the ankle steady'),
 ('tib','tib',ST,1,8,3,'Tibialis raise',[('','Dumbbell between the feet, roller under the knees.'),('','Toes up, stop at flat. Lower slowly.')],'RDL to box, left',8,[('Toes up',2),('Down',3)],'Sitting with the legs out, a roller under the knees and a light dumbbell held between the feet. The toes pull up until the feet are flat, then lower slowly.','Front of the shin'),
 ('wallcalf','wallcalf',ST,3,8,3,'Wall calf raise',[('','Push through the balls of both feet so the heels lift.'),('','Lower slowly.')],'Kettlebell hand-offs, left',8,[('Up',2),('Down',3)],'Lying down with both feet flat on a wall. The heels lift off the wall, then lower slowly.','Calf and Achilles'),
 ('ecc','standcalf',ST,5,8,3,'Slow lowering calf raise',[('','By the wall. Up on both feet, then five full seconds down.')],'Tip-toe march',8,[('Up',1.5),('Lower',5)],'Standing in sneakers, seen from behind. Both heels rise, then take five seconds to lower.','Calf and Achilles'),
 ('tiptoe','tiptoe',ST,6,8,2,'Tip-toe march',[('','Near the counter. Up on your toes, march in place.'),('','Slow. Fight for height.')],'Seated calf raise, cuff on',0,[('March',45)],'Marching in place on tiptoe in sneakers, seen from behind.','Calf and Achilles on the standing leg'),
 ('wcalf','wcalf',ST,7,8,4,'Seated calf raise, cuff on',[('','Press up onto the ball of the foot.'),('','Hold three seconds, lower slowly.')],'Standing calf raise, cuff on',8,[('Up',1.5),('Hold',3),('Down',2)],'Seated, left knee bent. The heel rises onto the ball of the foot, holds, and lowers slowly.','Deep calf (soleus)'),
 ('standcalf','standcalf',ST,8,8,4,'Standing calf raise, cuff on',[('','One hand on the wall. Rise evenly on both feet, heels straight up.'),('','Lower slowly.')],'',8,[('Up',1.5),('Down',2)],'Standing in sneakers, seen from behind. Both heels rise straight up and lower slowly.','Calf and Achilles'),
 ('pfwall','pfwall',OF,1,5,4,'Ball press into wall',[('','Foot pointed, never up past flat. Leg relaxed.'),('','Ease into the ball. Two or three out of ten the whole way.')],'Inversion hold at wall',1,[('Press',2),('Hold',9),('Release',2)],'Sitting with the left leg out straight, a ball between the ball of the foot and the wall. The pointed foot eases into the ball and holds.','Calf and Achilles'),
 ('invwall','invwall',OF,2,5,5,'Inversion hold at wall',[('','Ease the inside of the foot into the ball.'),('','Hold gently, leg relaxed.')],'Balance with clock reach, left',1,[('Press',2),('Hold',9),('Release',2)],'Sitting beside a low wall with the left leg out straight, a ball between the inside edge of the foot and the wall. The foot eases into the ball and holds.','Tendon behind the inner ankle (tibialis posterior)'),
 ('balance2','balance',OF,3,5,1,'Balance with clock reach, left',[('','Fingertips on the counter. Stay tall on the left foot.'),('','Reach the right foot out, tap lightly, come back.')],'Lateral step-down, left',10,[('Reach',2),('Center',2)],'Standing on the left foot. The right foot taps the front, side and back points of a clock on the floor, coming back to the middle each time.','Both sides of the shin, keeping the ankle steady'),
 ('stepdown','stepdown',OF,4,5,3,'Lateral step-down, left',[('','Hand near the wall or rail. Sit back into the hip, knee over the second toe.'),('','Tap the right heel, no weight on it.')],'Heel raise hold on step',8,[('Lower',3),('Hold',2),('Up',2)],'Standing on a step on the left foot. The left knee bends and the hips sit back until the right heel taps the floor, then he presses back up.','Thigh and hip'),
 ('stepheel','stepheel',OF,5,5,1,'Heel raise hold on step',[('','Hand on the rail. Rise only until the feet are level, and hold.'),('','Even on both feet.')],'',10,[('Up',2),('Hold',8),('Down',2),('Rest',2)],'Balls of both feet on the edge of a step, heels hanging off. The heels rise until the feet are level, hold, and lower slowly.','Calf and Achilles')]
X=[e for e in X if os.path.exists(f'sheets/{e[1]}.json') and all(f'{e[1]}-{l}' in U for l in 'SMB')]
def pingpong(n,up,hold,down,rest):
    """frame, ms for one rep: 0..n-1 and back"""
    a,b=up/(n-1),down/(n-1); return [(0,a/2)]+[(i,a) for i in range(1,n-1)]+[(n-1,a/2+hold+b/2)]+[(i,b) for i in range(n-2,0,-1)]+[(0,b/2+rest)]
def eased(o,k,T):
    """frames spaced evenly along the move, played with a soft start and stop"""
    from loops import ease; n=len(o); d=ease(n,T); up=[(o[i],d[i]) for i in range(n)]; c=n//2; return up,up[::-1],c
def steps(e):
    """(frame, ms) for one whole loop, and which frame to rest on"""
    k=e[1]; n=json.load(open(f'sheets/{k}.json'))['frames']; ph=[int(s*1000) for _,s in e[10]]
    if k=='subtalar': u,d,c=eased(range(17),k,1500); return u[c:]+d+u[:c],8
    if k=='midfoot': u,d,c=eased(range(17),k,1500); u2,d2,c2=eased(range(17,28),k,1350); return (u[c:]+d+u[:c])*2+(u2[c2:]+d2+u2[:c2])*2,8
    if k=='cuboid': u,d,c=eased(range(15),k,1200); return u+d,14
    if k=='pfpa': u,d,c=eased(range(n),k,1500); return u+d,n-1
    if k in('dance',): return [(i,4000/n) for i in range(n)],0
    if k=='tiptoe': return [(i,3600/n) for i in range(n)],n*3//4
    if k=='balance':
        s=[]
        for r in range(3):
            t=[2000*math.asin(math.sqrt(j/10))/(math.pi/2)*.9 for j in range(11)]; ds=[(t[1])/2]+[(t[j+1]-t[j-1])/2 for j in range(1,10)]+[(t[10]-t[9])/2]; ix=[0]+[r*10+j for j in range(1,11)]; s+=[(0,ds[0]+100)]+[(ix[j],ds[j]) for j in range(1,10)]+[(ix[10],2*ds[10]+200)]+[(ix[j],ds[j]) for j in range(9,0,-1)]+[(0,ds[0]+100)]
        return s,10
    if k in('pump',): return pingpong(n,ph[0],150,ph[1],150),n-1
    if k in('kneewall','wcalf','pfwall','invwall'): return pingpong(n,ph[0],ph[1],ph[2],0 if k in('kneewall','wcalf') else 1200),n-1
    if k=='stepheel': return pingpong(n,*ph),n-1
    if k=='stepdown': return pingpong(n,ph[0],ph[1],ph[2],0),n-1
    return pingpong(n,ph[0],100,ph[1],100),n-1
def css(e):
    i,k=e[0],e[1]; m=json.load(open(f'sheets/{k}.json')); c,r=m['grid']; s,rest=steps(e); g=[]
    for f,t in s:
        if g and g[-1][0]==f: g[-1]=(f,g[-1][1]+t)
        else: g.append((f,t))
    T=sum(t for _,t in g); pos=lambda f:f'{round(100*(f%c)/(c-1),3):g}% {round(100*(f//c)/(r-1),3):g}%'; o=[]; a=0
    for f,t in g: o.append(f'{100*a/T:.3f}%{{background-position:{pos(f)}}}'); a+=t
    L=f'.x-{i}'; out=[f'@keyframes {i}-p{{{"".join(o)}}}',f'{L}>*{{background-size:{c*100}% {r*100}%;background-position:{pos(rest)};animation:{i}-p {T:.0f}ms step-end infinite}}']
    out+=[f'{L}>.{l}{{background-image:url({U[f"{k}-{l}"]})}}' for l in 'FBMS' if f'{k}-{l}' in U]
    return '\n'.join(out),T,T
DOT={'hold':('#a9c2b6','#7f9c8f'),'move':('#2f7a69','#2f7a69'),'press':('#e08a1e','#e08a1e')}
FONT='<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700;12..96,800&family=Instrument+Sans:wght@400;500;600;700&display=swap">'
def main():
    C=[];D=[]
    for e in X:
        s,T,Z=css(e); C.append(s); k=e[1]
        D.append(dict(id=e[0],session=e[2],at=e[3],of=e[4],sets=e[5],name=e[6],cues=[dict(d=DOT[d][0] if d else '',b=DOT[d][1] if d else '',t=t) for d,t in e[7]],next=e[8],reps=e[9],ph=e[10],T=round(T),alt=e[11],u=[U[f'{k}-{l}'] for l in 'SMBF' if f'{k}-{l}' in U]))
    body=open('main.tpl.html').read(); body=body.replace('/*CSS*/','\n'.join(C)).replace('/*DATA*/',json.dumps(D,ensure_ascii=False).replace('</','<\\/')); open('mock/project/Main.dc.html','w').write(body); return D
if __name__=='__main__':
    D=main(); print(len(D),'moves',os.path.getsize('mock/project/Main.dc.html')//1024,'KB'); [print(' ',d['id'],d['T'],'ms a rep') for d in D]
