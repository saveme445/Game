"""2D static-texture motion lab. All motion is computed, not generated frames.
Conservative per-frame bound on moving layer corners, body knots, and equipment vertices.
"""
import math,json,argparse,subprocess
from pathlib import Path
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
from scipy.interpolate import PchipInterpolator
IDS=['apex','vanguard','priest','ranger','shadowblade','arcanist']
NAMES=['APEX / SWORD','VANGUARD / SHIELD','PRIEST / BLESSING','RANGER / BOW','SHADOWBLADE / DAGGERS','ARCANIST / STAFF']
J=np.array([[[[188,107],[142,157],[105,214]],[[283,121],[321,163],[359,215]]],[[[661,103],[613,159],[580,213]],[[771,112],[807,155],[843,215]]],[[[1146,114],[1105,175],[1068,222]],[[1222,121],[1270,180],[1321,224]]],[[[181,645],[139,695],[106,745]],[[291,651],[333,705],[368,752]]],[[[676,655],[628,711],[589,761]],[[744,658],[790,712],[834,761]]],[[[1117,640],[1080,709],[1059,758]],[[1245,648],[1288,712],[1325,757]]]],float)
FPS=60;LIMIT=6.;END=5.4;S=.68;OFFSET=np.array([80.,20.]);SIZE=(637,577)
# Seconds, hip translation, compression, lean, arm0 shoulder/elbow, arm1 shoulder/elbow, blade wrist angle.
# Authored preparatory, loading, acceleration, follow-through and recovery poses; continuous PCHIP.
K=[
[[0,0,0,0,6,8,-8,8,-10],[.45,-3,5,-2,12,10,-12,10,-15],[1.1,-14,14,-9,65,22,-24,12,-33],[1.55,-20,17,-12,89,27,-25,14,-35],[1.72,-13,15,-8,79,27,-25,14,-30],[2.03,17,8,10,-15,12,-22,13,22],[2.35,25,13,10,-31,8,-15,10,30],[2.8,18,14,6,-25,9,-12,9,20],[3.8,0,0,0,6,8,-8,8,-10],[5.4,0,0,0,6,8,-8,8,-10]],
[[0,0,0,0,8,8,-10,-8,0],[.5,-4,6,-2,12,14,-20,-17,0],[1.2,-11,17,-5,15,24,-44,-30,0],[1.7,-13,23,-7,14,26,-52,-32,0],[2.0,-24,27,-11,5,16,-37,-19,0],[2.28,-13,20,-5,12,24,-49,-28,0],[3.0,-9,15,-4,12,20,-43,-24,0],[4.1,0,0,0,8,8,-10,-8,0],[5.4,0,0,0,8,8,-10,-8,0]],
[[0,0,0,0,8,7,-10,-5,0],[.6,-3,7,-3,14,12,-20,-15,0],[1.35,-2,4,-1,35,17,-39,-22,0],[2.1,4,0,2,44,15,-44,-20,0],[2.8,3,1,1,39,17,-40,-18,0],[3.5,-1,4,0,21,13,-25,-13,0],[4.4,0,0,0,8,7,-10,-5,0],[5.4,0,0,0,8,7,-10,-5,0]],
[[0,0,0,0,0,0,0,0,0],[.7,-3,4,-2,0,0,0,0,0],[1.35,-4,5,-2,0,0,0,0,0],[2.65,-9,6,-4,0,0,0,0,0],[3.05,-9,6,-4,0,0,0,0,0],[3.4,-6,7,-2,0,0,0,0,0],[4.5,0,0,0,0,0,0,0,0],[5.4,0,0,0,0,0,0,0,0]],
[[0,0,0,0,4,8,-5,-8,-5],[.55,-10,16,-6,20,26,-15,-13,-20],[1.2,-18,25,-10,49,36,-33,-20,-30],[1.55,-20,27,-12,60,30,-42,-16,-32],[1.9,18,14,11,-30,12,23,-7,25],[2.2,21,18,9,-23,10,18,-8,20],[2.75,9,10,4,26,22,-32,-15,-15],[3.02,17,14,9,-26,11,27,-8,22],[3.5,12,18,4,-16,12,17,-6,5],[4.4,0,0,0,4,8,-5,-8,-5],[5.4,0,0,0,4,8,-5,-8,-5]],
[[0,0,0,0,6,8,-6,-8,0],[.65,-5,8,-3,16,16,-19,-14,0],[1.4,-2,4,0,30,17,-36,-17,0],[2.15,3,0,2,48,12,-47,-12,0],[2.8,2,2,1,42,17,-43,-15,0],[3.45,-3,7,-2,23,15,-24,-14,0],[4.4,0,0,0,6,8,-6,-8,0],[5.4,0,0,0,6,8,-6,-8,0]]]
C=[PchipInterpolator(np.array(k)[:,0],np.array(k)[:,1:],axis=0) for k in K]
# bow grip, relative to source cell. The free hand reaches the resting string first.
# t, grip x/y, free hand x/y. At 1.35s free hand = resting string; until release it stays on string.
B=np.array([[0,367,215,106,208],[.65,320,180,170,187],[1.35,310,160,268,160],[1.7,327,144,263,144],[2.65,353,129,210,129],[3.05,353,129,210,129],[3.38,353,129,195,142],[4.15,322,180,140,190],[5.4,367,215,106,208]],float)
BC=PchipInterpolator(B[:,0],B[:,1:],axis=0)
# Hold the resting string until contact; release the string continuously, not in one frame.
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def body_rows(p):
    dx,dy,lean=p[:3];y=np.array([0,80,120,200,265,345,425,475,536],float)
    return y,np.array([dx+lean*1.7,dx+lean*1.7,dx+lean*1.3,dx+lean*.6,dx,dx*.55,dx*.18,0,0]),np.array([dy,dy,dy,dy,dy,dy*.62,dy*.2,0,0])
def anchor(p,pose):
    y,x,d=body_rows(pose);return p+np.array([np.interp(p[1],y,x),np.interp(p[1],y,d)])
def rot(a,p):
    c,s=np.cos(a),np.sin(a);r=np.array([[c,-s],[s,c]]);return np.vstack([np.column_stack([r,p-r@p]),[0,0,1]])
def transform(m,p):return np.asarray(p)@m[:2,:2].T+m[:2,2]
def angle(v):return np.arctan2(v[1],v[0])
def arm_ik(j,p,w,side):
    a,b,c=j;L=np.linalg.norm(b-a);M=np.linalg.norm(c-b);v=w-p;d=np.linalg.norm(v);u=v/max(d,1e-8);D=np.clip(d,abs(L-M)+.05,L+M-.05);x=(L*L-M*M+D*D)/(2*D);y=np.sqrt(max(0,L*L-x*x));e=p+x*u+side*y*np.array([-u[1],u[0]]);w=p+D*u
    m=rot(angle(e-p)-angle(b-a),a);m[:2,2]+=p-a;n=m@rot(angle(w-e)-angle(transform(m,c)-transform(m,b)),b)
    return m,n,w,float(np.linalg.norm(v-D*u))
def linepoints(a,b,w):
    a,b=np.asarray(a),np.asarray(b);u=b-a;u=np.array([-u[1],u[0]])/max(np.linalg.norm(u),1e-8)*w;return np.array([a+u,a-u,b+u,b-u])
class Actor:
    def __init__(self,root,i):
        self.i=i;self.j=J[i]-[i%3*477,i//3*537];self.body=np.array(Image.open(root/f'{IDS[i]}-body.png').convert('RGBA'));self.arms=[[np.array(Image.open(root/f'{IDS[i]}-arm{s}-{p}.png').convert('RGBA')) for p in ('upper','forearm')] for s in range(2)]
        self.corners=[]
        for pair in self.arms:
            for img in pair:
                x,y,w,h=cv2.boundingRect(img[:,:,3]);self.corners.append(np.array([[x,y],[x+w,y],[x,y+h],[x+w,y+h]],float))
        self.yy,self.xx=np.mgrid[0:round(SIZE[1]*S),0:round(SIZE[0]*S)].astype('float32')/S
    def state(self,t):
        t=np.clip(t,0,END);p=C[self.i](t);rows=body_rows(p);y,x,d=rows;points=[np.array([[xx+dx,yy+dy] for yy,dx,dy in zip(y,x,d) for xx in (0,477)])+OFFSET];mats=[];hands=[];errors=[]
        if self.i==3:
            targets=BC(t).reshape(2,2)+p[:2];g=targets[0];free=targets[1];targets=[free,g]
        for s,j in enumerate(self.j):
            a,b,c=j
            if self.i==3:
                # Opposite elbow branches preserve a continuous arm bend. Slightly constrained extension.
                m,n,w,err=arm_ik(j,anchor(a,p),targets[s],-1 if s==0 else 1);errors.append(err)
            else:
                m=rot(np.deg2rad(p[3+2*s]+p[2]*.25),a);m[:2,2]+=anchor(a,p)-a;n=m@rot(np.deg2rad(p[4+2*s]),b);w=transform(n,c)
            for mat in (m,n):
                points.append(transform(mat,self.corners[len(mats)])+OFFSET);mats.append(mat)
            hands.append(w+OFFSET)
        shapes=[]
        def add(kind,pts,color,width=2):
            pts=np.asarray(pts,float);shapes.append((kind,pts,color,width));points.append(pts)
        def sword(s,L):
            h=hands[s];m=mats[s*2+1];v=m[:2,:2]@np.array([-.74,.67] if s==0 else [.74,.67]);v=rot(np.deg2rad(p[7]),np.zeros(2))[:2,:2]@v;v/=np.linalg.norm(v);per=np.array([-v[1],v[0]]);q=h+v*8;tip=q+v*L
            add('poly',[q+per*5,tip-v*12+per*3,tip,tip-v*12-per*3,q-per*5],'#b5c1ce');add('line',[q,tip],'#eee9df',2);add('line',[q-per*11,q+per*11],'#ba9c67',4);add('line',[h-v*13,q],'#5d4134',6)
        if self.i in (0,4):
            sword(0,132 if self.i==0 else 65)
            if self.i==4:sword(1,65)
        elif self.i==1:
            h=hands[1];ang=np.deg2rad(p[5]*.2);m=rot(ang,np.zeros(2));add('poly',transform(m,[[-36,-60],[36,-60],[40,25],[0,68],[-40,25]])+h,'#566578',4);add('line',[h+[-20,0],h+[20,0]],'#c2a574',4)
        elif self.i==3:
            h=hands[1];free=hands[0];rest=h+[-42,0];pull=free if 1.35<=t<=3.05 else rest
            if t>3.05:
                # Start at actual solved release wrist; carry the release point with bow until rest.
                pr=C[3](3.05);jr=self.j;tt=BC(3.05).reshape(2,2)+pr[:2];_,_,w0,_=arm_ik(jr[0],anchor(jr[0][0],pr),tt[1],-1);_,_,w1,_=arm_ik(jr[1],anchor(jr[1][0],pr),tt[0],1);delta=w0-w1;pull=h+delta*(1-smooth((t-3.05)/.48))+np.array([-42,0])*smooth((t-3.05)/.48)
            bend=np.clip((h[0]-pull[0]-42)/100,0,1);a=np.linspace(-math.pi/2,math.pi/2,41);bow=np.stack([h[0]- (42+12*bend)*(1-np.cos(a)),h[1]+(87-8*bend)*np.sin(a)],1);add('line',bow,'#c1a16f',5);add('line',[bow[0],pull,bow[-1]],'#e7dfc8',2)
            # One arrow, carried by draw hand before release; after release follows a continuous trajectory.
            if t<=3.05:tail=free.copy()
            else:tail=w0+OFFSET+np.array([210*(t-3.05),0.])
            add('line',[tail,tail+[101,0]],'#baad8d',3);add('poly',[tail+[101,-4],tail+[110,0],tail+[101,4]],'#c9d3dc');add('line',[tail+[-3,-4],tail+[7,0],tail+[-3,4]],'#e1d6bc',2)
        else:
            h=hands[0 if self.i==2 else 1];v=np.array([-.08,-1.]);q=h+v*118;add('line',[h-v*110,q],'#8b6b47',6);add('ellipse',[q-15,q+15],'#dfbf82',4);add('ellipse',[q-6,q+6],'#a6b9d3',3)
        return p,mats,shapes,np.concatenate(points),hands,errors
    def frame(self,state):
        p,mats,shapes,_,_,_=state;y,x,d=body_rows(p);sy1=np.interp(self.yy[:,0]-OFFSET[1],y+d,y,left=-50,right=590);sy=np.broadcast_to(sy1[:,None],self.yy.shape);sx=self.xx-OFFSET[0]-np.interp(sy1,y,x)[:,None];im=Image.fromarray(cv2.remap(self.body,sx.astype('float32'),sy.astype('float32'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT));size=im.size
        for img,m in zip([z for pair in self.arms for z in pair],mats):
            mat=m[:2].copy();mat[:,2]+=OFFSET;mat*=S;im.alpha_composite(Image.fromarray(cv2.warpAffine(img,mat,size,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)))
        d=ImageDraw.Draw(im,'RGBA')
        for k,p,c,w in shapes:
            xy=[tuple(x) for x in p*S];w=max(1,round(w*S))
            if k=='poly':d.polygon(xy,fill=c,outline='#404752',width=w)
            elif k=='ellipse':d.ellipse(xy,outline=c,width=w)
            else:d.line(xy,fill=c,width=w,joint='curve')
        return im

def schedule(actors):
    # Retiming by a shared continuous clock: never independently clamp a joint/weapon.
    # Sample at 1ms, bound total travelled distance of the most mobile tracked point.
    ts=np.linspace(0,END,round(END*1000)+1);clock=[0.];prev=None;maxik=0
    for t in ts:
        states=[a.state(t) for a in actors];pts=np.concatenate([s[3] for s in states]);maxik=max(maxik,*[max(s[5],default=0) for s in states]);step=0 if prev is None else float(np.linalg.norm(pts-prev,axis=1).max());clock.append(clock[-1]+max(.001,step/(LIMIT*FPS*.97)));prev=pts
    clock=np.array(clock[1:]);clock-=clock[0];n=math.ceil(clock[-1]*FPS)+1;timeline=np.interp(np.linspace(0,clock[-1],n),clock,ts);allstates=[];maxmove=0;prev=None;by=[0.]*6;contact=0;rest=0
    for t in timeline:
        states=[a.state(t) for a in actors];pts=[s[3] for s in states]
        if prev is not None:
            for i,(p,q) in enumerate(zip(pts,prev)):by[i]=max(by[i],float(np.linalg.norm(p-q,axis=1).max()))
        prev=pts;allstates.append(states)
        if 1.35<=t<=3.05:
            bow=states[3];string=next(s[1] for s in bow[2] if s[0]=='line' and s[2]=='#e7dfc8');contact=max(contact,float(np.linalg.norm(string[1]-bow[4][0])))
    assert max(by)<=LIMIT+1e-5,by
    return timeline,allstates,dict(fps=FPS,frames=n,duration=n/FPS,max_native_px_per_frame=max(by),limit_native_px=LIMIT,by_role=dict(zip(IDS,by)),max_bow_string_contact_error_px=contact,max_ik_target_clamp_px=maxik,method='shared time retiming, layer corners, body lattice knots, equipment vertices; no discontinuous respawn')

def main():
    p=argparse.ArgumentParser();p.add_argument('--parts',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--verify-only',action='store_true');p.add_argument('--start',type=int,default=0);p.add_argument('--stop',type=int);p.add_argument('--name',default='party-v05.mp4');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);cv2.setNumThreads(1);actors=[Actor(a.parts,i) for i in range(6)];timeline,states,report=schedule(actors);(a.out/'report.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
    if a.verify_only:return
    W,H=1440,1000;fnt='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';font=ImageFont.truetype(fnt,24);small=ImageFont.truetype(fnt,15);proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(a.out/a.name)],stdin=subprocess.PIPE)
    snaps={int(np.argmin(abs(timeline-t))):name for t,name in [(0,'ready'),(1.35,'contact'),(2.65,'draw'),(3.3,'release'),(4.5,'recover')]}
    for f in range(a.start, min(a.stop or len(timeline),len(timeline))):
        t,ss=timeline[f],states[f]
        im=Image.new('RGB',(W,H),'#20252d');d=ImageDraw.Draw(im);d.text((24,15),'CLAUSUS / PARTY MOTION 05',font=font,fill='#efce96');d.text((25,49),'CONTINUOUS TIMELINE / FIXED DISPLACEMENT BUDGET / NO VFX',font=small,fill='#bdc4cb')
        for i,(actor,st) in enumerate(zip(actors,ss)):
            x=24+i%3*474;y=82+i//3*449;d.rounded_rectangle((x,y,x+448,y+430),radius=8,fill='#323944',outline='#59616b');d.text((x+14,y+10),NAMES[i],font=font,fill='#efce96');layer=actor.frame(st);im.paste(layer,(x+(448-layer.width)//2,y+39),layer)
            if i==3:
                phase='REACH' if t<1.35 else 'DRAW' if t<2.65 else 'HOLD' if t<3.05 else 'RELEASE' if t<3.55 else 'RECOVER';d.text((x+14,y+409),phase,font=small,fill='#e6c78e')
        if f in snaps:im.save(a.out/(snaps[f]+'.png'))
        proc.stdin.write(im.tobytes())
    proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':main()
