"""45-second stylized, hand-drawn 2.5D cinematic edit of actual Apex replay.
Actual Godot screenshots are used for gameplay shots. Artistic cut-ins are labelled.
No fabricated damage, boss death, body wound, or terrain state."""
import argparse,math,random,json,subprocess,wave
from pathlib import Path
from functools import lru_cache
from copy import deepcopy
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from combat_replay import Replay
from cinematic_render import font as fnt
W,H,FPS=1280,720,30
TAU=math.tau
PALETTE={"flame":(255,111,42),"frost":(89,207,246),"thunder":(174,124,255),"starcore":(255,201,115),"ritual":(200,157,255)}
GOLD=(238,212,162)
def cl(v,a=0,b=1):return max(a,min(b,v))
def rgb(c,a):return (*c,int(cl(a,0,255)))
def pt(x,y):return (round(x),round(y))
def poly(d,p,c,outline=(12,13,24,255),width=2):
    d.polygon(p,fill=c)
    if outline:d.line(p+[p[0]],fill=outline,width=width,joint="curve")
def ellipse(d,p,rx,ry,col,outline=None,width=1):
    d.ellipse((p[0]-rx,p[1]-ry,p[0]+rx,p[1]+ry),fill=col,outline=outline,width=width)
def txt(d,p,s,n,c=GOLD,anchor=None):d.text(p,str(s),font=fnt(n),fill=c,anchor=anchor,stroke_width=0)
def line(d,p,c,w=2):d.line(p,fill=c,width=max(1,int(w)),joint="curve")
def mix(a,b,u):return tuple(int(x+(y-x)*u) for x,y in zip(a,b))
@lru_cache(None)
def sky():
    # Deliberately matte, grainy charcoal landscape. No polished AI stills.
    y,x=np.mgrid[:H,:W];v=y/H;noise=np.random.default_rng(61).normal(0,2.3,(H,W))
    a=np.stack([18+44*v+noise,23+31*v+noise,41+24*v+noise],2)
    im=Image.fromarray(np.clip(a,0,255).astype("uint8"));d=ImageDraw.Draw(im,"RGBA")
    rng=random.Random(620)
    for i in range(5):
        points=[(0,290+i*12)]
        for x0 in range(0,W+100,75):points.append((x0,240+i*14+rng.randrange(-58,58)))
        points += [(W,H),(0,H)];poly(d,points,(20+i*5,26+i*5,42+i*4,255),None)
    for x0,h in [(130,65),(186,102),(341,54),(1110,98),(1040,62),(945,44)]:
        poly(d,[(x0-15,298),(x0-8,298-h),(x0+10,298-h-15),(x0+19,298)],(18,24,37,255),None)
    return im
class Camera:
    def __init__(self,origin,target,zoom=1,tilt=.42,shake=(0,0)):
        self.center=((origin[0]+target[0])/2,(origin[1]+target[1])/2)
        dx=target[0]-origin[0];dy=target[1]-origin[1];n=math.hypot(dx,dy)
        self.x=(dx/n,dy/n) if n>.01 else (1,0);self.y=(-self.x[1],self.x[0])
        self.scale=min(46,850/max(14,n+13))*zoom;self.tilt=tilt;self.shake=shake
    def pos(self,p,z=0):
        x=p[0]-self.center[0];y=p[1]-self.center[1]
        u=x*self.x[0]+y*self.x[1];v=x*self.y[0]+y*self.y[1]
        # Mild perspective and projected horizontal circles.
        s=self.scale*cl(1+v*.012,.48,1.55)
        return (W*.5+u*s+self.shake[0],H*.66+v*s*self.tilt-z*s*.9+self.shake[1]),s,v
def ground(im,cam,t):
    d=ImageDraw.Draw(im,"RGBA");d.rectangle((0,310,W,H),fill=(41,36,43,255))
    rng=random.Random(45)
    # Static rocky material tied to world coordinates, broken strokes rather than grid.
    cx,cy=cam.center
    for j in range(-32,34,2):
        for i in range(-35,36,2):
            q=(int(cx)+i,int(cy)+j);p,s,v=cam.pos(q)
            if not (-100<p[0]<W+100 and 310<p[1]<H+50):continue
            h=rng.uniform(.2,1.1);w=s*rng.uniform(.35,1.2)
            col=rng.choice([(53,45,51,255),(46,41,48,255),(61,48,49,255),(32,32,42,255)])
            poly(d,[(p[0]-w,p[1]),(p[0]-w*.3,p[1]-s*.16*h),(p[0]+w*.6,p[1]-s*.05),(p[0]+w,p[1]+s*.08),(p[0]-w*.3,p[1]+s*.12)],col,None)
            if rng.random()<.14:
                line(d,[(p[0]-w*.6,p[1]),(p[0],p[1]-s*.09),(p[0]+w*.65,p[1]+s*.1)],(20,21,30,190),1)
    for j in range(45):
        rng2=random.Random(j*91)
        x=(rng2.random()*W+ t*(3+j%6))%W;y=340+rng2.random()*300
        ellipse(d,(x,y),1+j%2,.9,(188,151,121,55))
def limb(d,pts,c,w,highlight=None):
    line(d,pts,(10,12,20,255),w+4);line(d,pts,c,w)
    if highlight:line(d,[(x-1,y-1) for x,y in pts],highlight,max(1,w*.24))
def actor(d,p,s,row,cid,t,action="",active=False):
    # Articulated stylized figures, hand-designed flat planes, ink outline, asymmetric scratches.
    x,y=p;size=s*(1.55 if cid=="a" else 1.12);size=cl(size,9,115)
    face=row.get("facing",[1,0]);sgn=1 if face[0]>=0 else -1
    if cid=="a":sgn=1
    phase=t*.9+(sum(map(ord,cid))%11);step=math.sin(phase)*.12
    attack=action=="strike";cast=action in PALETTE or active
    def P(a,b):return (x+a*size*sgn,y+b*size)
    ellipse(d,(x,y+1),size*.36,size*.11,(7,9,16,115))
    base=(63,83,109,255) if cid=="a" else (70,75,97,255) if not active else (86,63,113,255)
    if cid=="a":
        cape=[P(-.07,-.8),P(-.42,-.62),P(-.64-.11*math.sin(phase),-.06),P(-.25,.03),P(.05,-.35)]
        poly(d,cape,(110,37,47,255),(23,18,29,255),2)
        line(d,[P(-.09,-.75),P(-.36,-.43),P(-.54,-.07)],(167,66,58,180),2)
    hip=P(0,-.48);shoulder=P(0,-.85);head=P(.015,-1.02)
    for side in (-1,1):
        knee=P(.14*side+step*side,-.26);foot=P(.22*side+step*side,-.01)
        limb(d,[hip,knee,foot],base,size*.12,(131,139,153,255))
        limb(d,[foot,P(.28*side+step*side,.005)],(29,34,47,255),size*.12)
    poly(d,[P(-.17,-.86),P(.15,-.84),P(.11,-.48),P(-.11,-.48)],base,(15,17,26,255),2)
    poly(d,[P(-.16,-.84),P(.02,-.82),P(.11,-.57),P(-.08,-.56)],(134,148,167,255) if cid=="a" else (111,98,143,255),None)
    line(d,[P(-.12,-.59),P(.1,-.61)],(28,30,44,255),2)
    arm=P(.22,-.68 if not cast else -.98);hand=P(.41,-.58 if not cast else -1.12)
    if attack:arm=P(.23,-.97);hand=P(.56,-.87)
    limb(d,[shoulder,arm,hand],base,size*.12,(159,166,183,255))
    limb(d,[P(-.12,-.82),P(-.28,-.66),P(-.19,-.49)],base,size*.12)
    ellipse(d,head,size*.13,size*.155,(211,174,145,255),(17,19,29,255),2)
    hair=(212,218,225,255) if cid=="a" else (118,103,108,255)
    poly(d,[P(-.15,-1.04),P(-.13,-1.17),P(.08,-1.18),P(.18,-1.08),P(.10,-1.09),P(.02,-1.01),P(-.035,-1.10),P(-.12,-.97)],hair,(38,40,54,255),1)
    line(d,[P(.065,-1.045),P(.125,-1.043)],(66,179,230,255) if cid=="a" else (28,27,40,255),max(1,size*.022))
    if cid=="a":
        tip=P(.96,-.65 if attack else -1.45 if cast else -.15)
        limb(d,[hand,tip],(205,224,233,255),max(2,size*.045),(255,249,220,255))
        line(d,[P(.34,-.62),P(.46,-.52)],(220,170,89,255),max(2,size*.045))
    elif active:
        limb(d,[hand,P(.47,-1.35)],(169,128,203,255),size*.035)
        ellipse(d,P(.47,-1.35),max(2,size*.06),max(2,size*.06),(221,188,255,230))
def dragon(d,p,s,t,hit=0):
    # Deliberately rough, broad creature silhouette with moving wings and jaw.
    x,y=p;S=cl(s*1.13,15,70);f=math.sin(t*.14)*.38
    def P(a,b):return (x+a*S,y+b*S)
    ellipse(d,P(0,0),S*3.3,S*.65,(8,10,19,130))
    for side in (-1,1):
        w=[P(side*.15,-2.9),P(side*1.4,-4.0-f),P(side*3.8,-5.2-f),P(side*4.2,-3.6),P(side*3.0,-3.75),P(side*2.6,-2.6),P(side*1.8,-3.0),P(side*.7,-2.2)]
        poly(d,w,(61,41,59,255),(12,15,25,255),3)
        for a,b in ((3.8,-5.2-f),(4.2,-3.6),(2.6,-2.6),(1.8,-3.0)):
            line(d,[P(side*.2,-2.8),P(side*1.35,-4.0-f),P(side*a,b)],(129,78,87,255),3)
        line(d,[P(side*.15,-2.9),P(side*1.4,-4.0-f),P(side*3.8,-5.2-f)],(187,109,105,255),2)
    tail=[P(.4,-1.45),P(1.6,-1.3),P(2.8,-.8),P(3.6,-.9),P(4.4,-1.6),P(3.5,-.45),P(2.2,-.3),P(.5,-.85)]
    poly(d,tail,(51,41,55,255),(10,13,24,255),3)
    for side in (-1,1):
        poly(d,[P(side*.5,-1.6),P(side*1.15,-.9),P(side*1.15,-.12),P(side*.6,0),P(side*.4,-.85)],(67,50,61,255),(14,16,26,255),3)
        for j in range(3):poly(d,[P(side*(.57+j*.14),-.1),P(side*(.64+j*.14),.08),P(side*(.73+j*.14),-.1)],(184,144,116,255),None)
    body=[P(-.75,-1.0),P(-1.15,-2.0),P(-.68,-2.85),P(.3,-3.15),P(.95,-2.3),P(.86,-1.15),P(.1,-.65)]
    poly(d,body,(74,52,65,255),(13,14,25,255),3)
    for j in range(6):
        yy=-2.7+j*.29
        poly(d,[P(-.58,yy),P(.18,yy-.15),P(.64,yy+.08),P(.08,yy+.21)],(107-j*5,62-j*3,71-j*2,255),(46,33,48,255),1)
    neck=[P(-.5,-2.6),P(-1.22,-3.85),P(-2.05,-4.0),P(-2.48,-3.68),P(-1.98,-3.3),P(-1.2,-2.45)]
    poly(d,neck,(87,55,64,255),(14,15,24,255),3)
    poly(d,[P(-1.2,-3.75),P(-1.25,-4.5),P(-1.73,-3.87),P(-1.98,-4.32),P(-2.12,-3.8)],(205,157,118,255),(24,20,29,255),2)
    poly(d,[P(-2.5,-3.65),P(-2.7,-3.45),P(-2.13,-3.32),P(-1.85,-3.52)],(48,31,46,255),(13,15,23,255),2)
    ellipse(d,P(-1.94,-3.67),S*.1,S*.065,(255,111,63,255))
    for j in range(4):poly(d,[P(-2.5+j*.13,-3.5),P(-2.45+j*.13,-3.34),P(-2.38+j*.13,-3.5)],(221,191,159,255),None)
    if hit>0:
        # Energy fissures and silhouette impact, not a literal anatomical hitbox change.
        for j in range(8):
            angle=j*TAU/8;line(d,[P(-.25,-2),P(-.25+math.cos(angle)*.35,-2+math.sin(angle)*.35),P(-.25+math.cos(angle+.2)*.65,-2+math.sin(angle+.2)*.65)],(255,134,64,int(255*hit)),max(1,S*.045))
        ellipse(d,P(-.25,-2),S*.22,S*.22,(255,235,180,int(240*hit)))
def ring(d,cam,center,r,z,angle,col,width=2,progress=1):
    n=max(3,int(96*progress));points=[]
    for i in range(n+1):
        a=angle+TAU*progress*i/n;points.append(cam.pos((center[0]+r*math.cos(a),center[1]+r*math.sin(a)),z)[0])
    line(d,points,col,width)
def rune_ring(d,cam,center,r,z,angle,col,u):
    ring(d,cam,center,r,z,angle,col,2,u);ring(d,cam,center,r*.87,z,angle,col,1,u)
    for i in range(int(24*u)):
        a=angle+i*TAU/24;p=cam.pos((center[0]+r*.88*math.cos(a),center[1]+r*.88*math.sin(a)),z)[0];q=cam.pos((center[0]+r*.98*math.cos(a+.03),center[1]+r*.98*math.sin(a+.03)),z)[0]
        line(d,[p,q],col,2)
    for i in range(3):
        a=angle+i*TAU/3;b=a+TAU/3;u0=cam.pos((center[0]+r*.82*math.cos(a),center[1]+r*.82*math.sin(a)),z)[0];v0=cam.pos((center[0]+r*.82*math.cos(b),center[1]+r*.82*math.sin(b)),z)[0]
        line(d,[u0,(u0[0]+(v0[0]-u0[0])*u,u0[1]+(v0[1]-u0[1])*u)],col,1)
def aura(im,fx):
    # Controlled halo under crisp line art.
    light=fx.convert("RGB");blur=light.resize((320,180),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(4)).resize((W,H),Image.Resampling.BILINEAR)
    return ImageChops.screen(Image.alpha_composite(im.convert("RGBA"),fx).convert("RGB"),blur)
def cinematic(v,t,kind,stage,u,ev):
    people={p["id"]:p for p in v["people"]};hero=people.get("a");boss=people.get("beast1")
    origin=ev.get("origin",hero["tile"] if hero else [1250,1000]);target=ev.get("target",boss["tile"] if boss else [1250,1000])
    age=cl((t-ev.get("tick",t))/30);zoom=1.05+.12*math.sin(math.pi*u)
    if stage=="charge":zoom=1.45
    shake=(0,0)
    if stage=="release" and age<.4:shake=(math.sin(t*8)*14*(1-age),math.cos(t*11)*9*(1-age))
    cam=Camera(origin,target,zoom,.37 if stage=="charge" else .47,shake)
    im=sky().copy();ground(im,cam,t);d=ImageDraw.Draw(im,"RGBA")
    apex=v.get("apex",{});r=v.get("raid_ritual",{})
    # Actual temporary burn cells. Their surface is artistic, hazard footprint exact.
    for row in apex.get("scorch",[]):
        p,s,_=cam.pos(row["tile"]);a=cl((row["until"]-t)/55)
        if not -60<p[0]<W+60 or not 300<p[1]<H+30:continue
        poly(d,[(p[0]-s*.6,p[1]),(p[0],p[1]-s*.2),(p[0]+s*.6,p[1]),(p[0],p[1]+s*.2)],(91,36,22,int(a*230)),None)
        line(d,[(p[0]-s*.45,p[1]),(p[0]-s*.13,p[1]-s*.05),(p[0]+s*.08,p[1]+s*.09),(p[0]+s*.42,p[1])],(255,99,29,int(a*230)),max(1,s*.055))
        for j in range(3):
            h=(.3+.3*math.sin(t*.7+j*3+p[0]))*s*a
            poly(d,[(p[0]+j*3-4,p[1]),(p[0]+j*3,p[1]-h),(p[0]+j*3+4,p[1])],(247,113+j*42,38,int(a*220)),None)
    # Layer depth for the ensemble, hero actually occupies the recorded tile.
    rows=sorted(people.values(),key=lambda row:cam.pos(row["tile"])[2])
    impact=any(h["id"]=="beast1" for h in ev.get("hit",[]))
    for row in rows:
        cid=row["id"];p,s,_=cam.pos(row["tile"])
        if not -400<p[0]<W+400 or not 270<p[1]<H+250 or row["hp"]<=0:continue
        if cid=="beast1":dragon(d,p,s,t,(1-age) if stage=="release" and impact else 0)
        else:actor(d,p,s,row,cid,t,kind if cid=="a" else "",bool(cid in r.get("participants",[])))
    fx=Image.new("RGBA",(W,H));fd=ImageDraw.Draw(fx)
    col=PALETTE.get(kind,(224,188,255));p,scale,_=cam.pos(origin);q,_,_=cam.pos(target)
    if stage=="charge":
        z=apex.get("cast") or {};amount=cl((t-z.get("start",ev.get("start",t)))/max(1,z.get("due",ev.get("tick",t))-z.get("start",ev.get("start",t))))
        if kind=="ritual":
            center=r.get("center",origin);amount=cl(r.get("work",0)/max(1,r.get("work_max",320)));amount=max(amount,.15)
            for j,node in enumerate(r.get("nodes",[])):
                if j<len(r.get("node_work",[])) and r["node_work"][j]>0:
                    rune_ring(fd,cam,node,1.2,.03,t*.025,rgb(col,190),cl(r["node_work"][j]/100))
                    line(fd,[cam.pos(node)[0],cam.pos(center,2*amount)[0]],rgb(col,85*amount),2)
            origin=center
        for j in range(3):
            zheight=(.08+j*1.4)*amount
            rune_ring(fd,cam,origin,(2.6+j*.85) if kind!="ritual" else (7+j*2),zheight,t*.04*(1 if j%2==0 else -1),rgb(mix(col,(255,231,175),j*.28),220),amount)
        orb,ss,_=cam.pos(origin,3.8*amount);rr=max(4,scale*.74*amount)
        for j in range(6):ellipse(fd,orb,rr*(1.6-j*.15),rr*(1.6-j*.15),rgb(col,18+j*9))
        ellipse(fd,orb,rr*.48,rr*.48,(255,248,222,245))
        for j in range(46):
            a=j*2.399+t*.19;rad=(.55+(.9+math.sin(j*1.8))*(1-amount))*rr*2.8;dot=(orb[0]+math.cos(a)*rad,orb[1]+math.sin(a)*rad*.72)
            c=[(255,102,46),(93,207,255),(217,122,255),(255,224,131)][j%4]
            line(fd,[dot,(orb[0]+(dot[0]-orb[0])*.42,orb[1]+(dot[1]-orb[1])*.42)],rgb(c,155),2)
            ellipse(fd,dot,2,2,rgb(c,220))
    elif stage=="release":
        a=1-age;start,_,_=cam.pos(origin,2.5 if kind=="starcore" else .8);end,_,_=cam.pos(target,1.9 if kind=="starcore" else .1)
        rng=random.Random(int(ev.get("tick",0))*123)
        if kind in ("flame","starcore","ritual"):
            if kind=="ritual":start=(end[0]-40,-30)
            width=(64 if kind in ("starcore","ritual") else 27)*max(.03,a)
            for j in range(4):
                line(fd,[start,end],rgb(col,65+j*42),width*(1-.21*j))
            line(fd,[start,end],rgb((255,250,221),255*a),max(1,width*.18))
            for j in range(5):
                a0=j*TAU/5+t*.11;line(fd,[(start[0]+math.sin(a0)*width*.4,start[1]+math.cos(a0)*width*.4),(end[0]+math.cos(a0)*width*.7,end[1]+math.sin(a0)*width*.7)],rgb(mix(col,(255,252,230),.6),200*a),2)
        elif kind=="thunder":
            for j in range(5):
                path=[(end[0]+rng.uniform(-110,110)*(1-i/9),-20+(end[1]+20)*i/9) for i in range(10)]
                line(fd,path,rgb(col,215*a),7);line(fd,path,rgb((247,243,255),245*a),2)
        elif kind=="frost":
            for j in range(16):
                ang=j*TAU/16;point=(end[0]+math.cos(ang)*scale*2,end[1]+math.sin(ang)*scale*.8);top=(point[0]+rng.uniform(-12,12),point[1]-scale*rng.uniform(1.3,3.1)*max(.1,a))
                poly(fd,[(point[0]-7,point[1]),top,(point[0]+9,point[1])],rgb((127,224,255),210*a),rgb((231,249,255),225*a),1)
        for j in range(4):
            ring(fd,cam,target, max(.15,(age*7+j*.7)),.08,t*.02,rgb(col,160*a),max(1,5-j))
        for j in range(100 if kind=="starcore" else 45):
            ang=rng.random()*TAU;rr=(10+age*190)*rng.uniform(.2,1);x=end[0]+math.cos(ang)*rr;y=end[1]+math.sin(ang)*rr*.75
            line(fd,[(x,y),(x-math.cos(ang)*(8+18*a),y-math.sin(ang)*(8+18*a))],rgb(col,220*a),rng.randrange(1,4))
        if age<.055:fd.rectangle((0,0,W,H),fill=(255,236,196,int(145*(1-age/.055))))
    return aura(im,fx)
def audio(path,duration,cues):
    sr=48000;n=round(sr*duration);a=np.zeros((n,2),np.float32);rng=np.random.default_rng(80)
    def add(at,sig,pan=0):
        lo=max(0,int(at*sr));hi=min(n,lo+len(sig))
        if hi<=lo:return
        a[lo:hi,0]+=sig[:hi-lo]*math.sqrt((1-pan)/2);a[lo:hi,1]+=sig[:hi-lo]*math.sqrt((1+pan)/2)
    def impact(at,k,amp=1):
        x=np.arange(int(sr*2.5))/sr;noise=rng.standard_normal(len(x));f={"starcore":36,"ritual":42,"flame":68,"frost":180,"thunder":51,"strike":120}.get(k,55)
        env=np.minimum(1,x*110)*np.exp(-x*(2.3 if k in ("starcore","ritual") else 5.5))
        thud=np.sin(TAU*(f*x+28*(1-np.exp(-x*7))/7))*.45
        high=np.sin(TAU*(f*4*x+np.sin(x*9)*.1))*.12
        sig=(thud+high+noise*.13)*env*amp*.65
        add(at,sig,-.15);add(at+.11,sig*.18,.55);add(at+.21,sig*.09,-.55)
    # Tension-building original score: minor harmony, ostinato, bass, drums, synthetic choir texture.
    chords=[(55,82.41,110,130.81),(65.41,98,130.81,155.56),(49,73.42,98,116.54),(55,82.41,110,146.83)]
    for j in range(math.ceil(duration/3)):
        at=j*3;x=np.arange(int(sr*3.25))/sr;env=np.minimum(x*3,1)*np.minimum((3.25-x)*3,1)
        for i,f in enumerate(chords[j%4]):
            sig=sum(np.sin(TAU*f*k*x+.4*np.sin(x*(3.7+i)))/(k**1.8) for k in range(1,5))
            add(at,sig*env*.022*(-1 if i%2 else 1),(-1)**i*.6)
        if at>16:
            for i,f in enumerate(chords[j%4][1:]):
                s=(np.sin(TAU*f*2*x+.4*np.sin(x*4))+np.sin(TAU*f*2.006*x))*.013*env
                add(at,s,(-1)**i*.4)
    for i,at in enumerate(np.arange(0,duration,.36)):
        x=np.arange(int(sr*.31))/sr;f=chords[int(at//3)%4][i%4]*2
        add(at,(np.sin(TAU*f*x)+.28*np.sin(TAU*f*2*x))*np.exp(-x*11)*np.minimum(x*90,1)*.055,(-1)**i*.4)
        if i%4==0:impact(at,"beat",.42)
    for at,k in cues:impact(at,k,1.2 if k in ("starcore","ritual") else .7)
    # Brief pre-impact silence, then full dynamic range.
    for at,k in cues:
        if k=="starcore":
            i=max(0,int((at-.36)*sr));j=int(at*sr);a[i:j]*=np.linspace(1,.04,j-i)[:,None]
    x=np.arange(n)/sr;a=np.tanh(a*1.45)*.88*np.minimum(1,(duration-x)*1.5)[:,None]
    with wave.open(str(path),"wb") as f:f.setparams((2,2,sr,0,"NONE","not compressed"));f.writeframes((a*32767).astype("<i2").tobytes())
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--evidence",type=Path,required=True);parser.add_argument("--out",type=Path,required=True);a=parser.parse_args()
    root=a.evidence;out=a.out;out.mkdir(parents=True,exist_ok=True);result=json.loads((root/"result.json").read_text())
    rp=Replay(root/"apex.gz");frames=[]
    for i in range(len(rp.frames)):
        if i:rp.step()
        frames.append(deepcopy(rp.state))
    evs={}
    for k in PALETTE:
        if k=="ritual":continue
        ev=next(e for e in result["events"] if e["type"]=="release" and e["kind"]==k and any(h["id"]=="beast1" for h in e["hit"]))
        start=next(e for e in reversed(result["events"]) if e["kind"]==k and e["type"]=="start" and e["tick"]<ev["tick"])
        evs[k]=dict(ev,start=start["tick"])
    ri=next((v for v in frames if v.get("raid_ritual",{}).get("release_start",-1)>=0),None)
    if ri:
        r=ri["raid_ritual"];evs["ritual"]={"tick":r["release_start"],"start":max(0,r["release_start"]-40),"origin":r["center"],"target":r["release_center"],"hit":[{"id":"beast1","damage":result["pulses"][0]}]}
    gp=sorted(root.rglob("replay-*.png"))
    if not gp:raise RuntimeError("Missing genuine Godot gameplay frames")
    blink=next(x["tick"] for x in result["actions"] if x["action"]=="scout_blink")
    # Real gameplay and editorial animated shots. Every hit shown matches a recorded event.
    shots=[("game","",0, max(45,blink+35),5,"瞬步切入・實機操作"),
           ("release","flame",evs["flame"]["tick"]-3,evs["flame"]["tick"]+21,4,"炎刃｜灼燒路徑"),
           ("release","frost",evs["frost"]["tick"]-2,evs["frost"]["tick"]+22,4,"霜晶｜凝結"),
           ("release","thunder",evs["thunder"]["tick"]-2,evs["thunder"]["tick"]+23,4,"雷鳴｜落雷"),
           ("game","",evs["thunder"]["tick"]-10,evs["starcore"]["start"],5,"自主隊友・戰場仍在運轉"),
           ("charge","starcore",evs["starcore"]["start"],evs["starcore"]["tick"]-1,8,"破界星核｜浮空術式"),
           ("release","starcore",evs["starcore"]["tick"],evs["starcore"]["tick"]+28,7,"破界星核｜釋放"),
           ("charge","ritual",evs["ritual"]["start"],evs["ritual"]["tick"]-1,2,"十二道術式｜共鳴"),
           ("release","ritual",evs["ritual"]["tick"],evs["ritual"]["tick"]+26,2,"十二道術式｜命中"),
           ("end","",len(frames)-1,len(frames)-1,4,"CLAUSUS")]
    total=sum(q[4] for q in shots);at=0;cues=[]
    for stage,k,lo,hi,dur,label in shots:
        if stage=="release":cues.append((at+.22,k))
        at+=dur
    audio(out/"score.wav",total,cues)
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ff,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(out/"score.wav"),"-vf","scale=1920:1080:flags=lanczos","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-movflags","+faststart","-shortest",str(out/"apex-trailer.mp4")]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE);count=0
    try:
        for stage,k,lo,hi,dur,label in shots:
            print("SHOT",stage,k,lo,hi,dur,flush=True)
            for i in range(round(dur*FPS)):
                u=i/(dur*FPS);t=cl(lo+(hi-lo)*u,0,len(frames)-1);v=frames[int(t)]
                if stage=="game":
                    idx=min(len(gp)-1,round(t/max(1,len(frames)-1)*(len(gp)-1)));g=Image.open(gp[idx]).convert("RGB")
                    g.thumbnail((W,640),Image.Resampling.LANCZOS);im=Image.new("RGB",(W,H),(9,13,22));im.paste(g,((W-g.width)//2,37))
                elif stage=="end":
                    im=cinematic(v,t,"ritual","release",u,evs["ritual"])
                else:im=cinematic(v,t,k,stage,u,evs[k])
                d=ImageDraw.Draw(im,"RGBA")
                d.rectangle((0,0,W,43),fill=(7,10,18,255));d.rectangle((0,H-61,W,H),fill=(7,10,18,255))
                txt(d,(23,8),"C L A U S U S",21,GOLD)
                txt(d,(W-23,10),"實機錄影・自動化操作" if stage=="game" else "電影化動畫原型・依實際戰鬥事件",17,(185,195,208),"ra")
                if stage=="end":
                    d.rectangle((0,43,W,H-61),fill=(6,9,16,215));txt(d,(W/2,245),"C L A U S U S",62,GOLD,"mm");txt(d,(W/2,345),"破界者",40,(237,229,208),"mm")
                    txt(d,(W/2,420),"掌握力量。與自主隊友並肩作戰。",24,(200,208,223),"mm")
                    txt(d,(W/2,480),"全能角色・開發候選版",19,(165,180,200),"mm")
                else:
                    txt(d,(24,H-50),label,25,GOLD)
                    txt(d,(W-24,H-48),f"古龍 {v['twenty']['boss_hp']:,} HP  ｜  破界者 {v['apex']['hp']} HP",19,(206,215,225),"ra")
                if stage=="release" and k=="starcore" and i==30:im.save(out/"poster.jpg",quality=94)
                if stage=="charge" and k=="starcore" and i==180:im.save(out/"charge.jpg",quality=94)
                p.stdin.write(im.tobytes());count+=1
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError("encode failed")
    except BaseException:p.kill();p.wait();raise
    (out/"score.wav").unlink()
    (out/"film.json").write_text(json.dumps({"duration":total,"fps":FPS,"frames":count,"shots":shots,"result":{k:v for k,v in result.items() if k not in ("actions","events")},"source":"actual Godot gameplay plus labelled procedural 2.5D cinematic"},ensure_ascii=False,indent=2))
    print("APEX_FILM_OK",total,count,flush=True)
if __name__=="__main__":main()
