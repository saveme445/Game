"""Static textured 2D motion study. Independently retimed role clips, leg IK + mesh skinning.
Requires previous party-rig-v05/motion.py and v03 part PNGs. No generated motion frames.
"""
import sys,math,json,argparse,subprocess
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from scipy.interpolate import PchipInterpolator
from numba import njit
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('party-v05','party-rig-v05')]
import motion as old
FPS=60;LIMIT=6.;S=.60;OFF=np.array([80.,20.]);IDS=old.IDS
LEGS=np.array([[[[207,277],[193,353],[165,476]],[[261,277],[282,354],[288,477]]],[[[686,280],[674,352],[646,475]],[[750,280],[764,354],[769,479]]],[[[1157,282],[1148,372],[1140,482]],[[1223,282],[1233,376],[1240,482]]],[[[212,812],[194,897],[168,1025]],[[263,812],[286,899],[291,1026]]],[[[691,789],[670,889],[650,1023]],[[742,789],[755,892],[769,1027]]],[[[1166,803],[1147,901],[1134,1023]],[[1225,803],[1236,903],[1247,1027]]]],float)
X=np.unique(np.r_[np.arange(0,477,24),476]);Y=np.unique(np.r_[np.arange(0,537,24),536]);V=np.array([(x,y) for y in Y for x in X],float);tri=[]
for j in range(len(Y)-1):
 for i in range(len(X)-1):
  a=j*len(X)+i;b=a+1;c=a+len(X);d=c+1;tri.extend([[a,b,d],[a,d,c]])
TRI=np.array(tri,np.int32)
@njit(cache=True)
def maps(dst,src,tri,w,h):
 mx=np.full((h,w),-100.,np.float32);my=mx.copy()
 for ids in tri:
  a,b,c=dst[ids[0]],dst[ids[1]],dst[ids[2]];sa,sb,sc=src[ids[0]],src[ids[1]],src[ids[2]];ux,uy=b[0]-a[0],b[1]-a[1];vx,vy=c[0]-a[0],c[1]-a[1];det=ux*vy-uy*vx
  if abs(det)<1e-8:continue
  for y in range(max(0,int(math.floor(min(a[1],b[1],c[1])))),min(h-1,int(math.ceil(max(a[1],b[1],c[1]))))+1):
   for x in range(max(0,int(math.floor(min(a[0],b[0],c[0])))),min(w-1,int(math.ceil(max(a[0],b[0],c[0]))))+1):
    qx,qy=x-a[0],y-a[1];u=(qx*vy-qy*vx)/det;v=(ux*qy-uy*qx)/det
    if u>=-1e-5 and v>=-1e-5 and u+v<=1.00001:mx[y,x]=sa[0]+u*(sb[0]-sa[0])+v*(sc[0]-sa[0]);my[y,x]=sa[1]+u*(sb[1]-sa[1])+v*(sc[1]-sa[1])
 return mx,my

def area(v):
 a,b,c=v[TRI[:,0]],v[TRI[:,1]],v[TRI[:,2]];u=b-a;w=c-a;return u[:,0]*w[:,1]-u[:,1]*w[:,0]
RA=area(V)
def sm(u):u=np.clip(u,0,1);return u*u*(3-2*u)
def ik(j,hip,ankle):
 a,b,c=j;L=np.linalg.norm(b-a);M=np.linalg.norm(c-b);v=ankle-hip;d=np.linalg.norm(v);u=v/max(d,1e-8);D=np.clip(d,abs(L-M)+.05,L+M-.05);cross=(b-a)[0]*(c-b)[1]-(b-a)[1]*(c-b)[0];sgn=1 if cross<0 else -1;x=(L*L-M*M+D*D)/(2*D);y=np.sqrt(max(0,L*L-x*x));k=hip+x*u+sgn*y*np.array([-u[1],u[0]]);q=hip+D*u;m=old.rot(old.angle(k-hip)-old.angle(b-a),a);m[:2,2]+=hip-a;n=old.rot(old.angle(q-k)-old.angle(c-b),b);n[:2,2]+=k-b;return m,n,q,k,float(abs(d-D))
# authored hip, lean, shoulder, elbow and wrist paths
P={
'idle':[[0,0,0,0,8,8,-8,-8,0],[.7,0,2,1,10,8,-10,-8,0],[1.4,0,0,0,8,8,-8,-8,0]],
'walk':[[0,0,4,0,12,8,-14,-8,0],[.45,8,8,3,-8,9,-27,-8,0],[.9,12,4,3,22,9,7,-8,0],[1.35,7,8,3,-8,9,-27,-8,0],[1.8,0,4,0,12,8,-14,-8,0]],
'dodge':[[0,0,0,0,8,8,-8,-8,0],[.35,-8,20,-9,25,22,-20,-20,0],[.75,27,26,12,-20,18,20,-18,0],[1.12,32,13,7,-10,12,10,-12,0],[1.65,0,0,0,8,8,-8,-8,0]],
'overhead':[[0,0,0,0,8,8,-8,-8,0],[.5,-8,10,-8,70,18,-26,-10,-28],[.95,-15,15,-8,118,25,-32,-12,-42],[1.2,6,10,9,30,10,-23,-10,10],[1.42,22,13,12,-22,10,-16,-8,32],[2.05,9,6,4,-8,10,-10,-8,15],[2.55,0,0,0,8,8,-8,-8,0]],
'rising':[[0,0,0,0,8,8,-8,-8,0],[.5,-15,24,-9,-22,12,-20,-10,20],[.85,-18,25,-12,-38,9,-24,-12,35],[1.15,12,7,9,48,12,-19,-10,-30],[1.4,20,2,12,80,18,-10,-8,-38],[2.15,8,5,3,30,10,-10,-8,-12],[2.55,0,0,0,8,8,-8,-8,0]],
'thrust':[[0,0,0,0,8,8,-8,-8,0],[.5,-14,12,-8,32,34,-20,-12,-20],[.9,-16,15,-8,40,36,-18,-12,-25],[1.13,21,10,12,48,6,-12,-8,-38],[1.38,25,13,10,45,8,-12,-8,-38],[1.9,8,5,2,20,12,-10,-8,-10],[2.4,0,0,0,8,8,-8,-8,0]]}
P['horizontal']=[[0,0,0,0,8,8,-8,-8,0],[.45,-9,12,-7,42,24,-18,-10,-18],[.85,-15,17,-9,70,28,-22,-14,-20],[1.12,16,9,9,-5,15,-16,-8,25],[1.35,23,12,10,-25,9,-12,-8,32],[2.2,0,0,0,8,8,-8,-8,0]]
P['recoil']=[[0,0,0,0,8,8,-8,-8,0],[.12,-5,5,-3,12,12,-12,-12,0],[.35,-20,15,-10,24,18,-25,-20,0],[.7,-10,8,-5,14,12,-14,-12,0],[1.3,0,0,0,8,8,-8,-8,0]]
P['run']=[[0,0,10,5,12,15,-14,-15,0],[.27,8,15,7,-8,22,-25,-18,0],[.55,15,8,6,22,15,5,-14,0],[.82,8,15,7,-8,22,-25,-18,0],[1.1,0,10,5,12,15,-14,-15,0]]
def footpath(action,t,i):
 if action in ('walk','run'):
  q=min(t/(1.1 if action=='run' else 1.8)*2,1.9999999);k=int(q);z=q-k;out=np.zeros((2,2));out[k]=[(28 if action=='run' else 22)*np.sin(np.pi*z)**2,-(22 if action=='run' else 14)*np.sin(np.pi*z)**2];return out
 if action=='dodge':return np.array([[0.,0.],[35*sm(t/.75)*(1-sm((t-1.12)/.53)),-12*(np.sin(np.pi*np.clip(t/.75,0,1))**2+np.sin(np.pi*np.clip((t-1.12)/.53,0,1))**2)]])
 if action in ('overhead','rising','thrust','horizontal','signature') and i in (0,4):
  a,b,c,d=(.8,1.9,2.6,3.8) if action=='signature' else (.65,1.2,1.45,2.5);return np.array([[0.,0.],[24*sm((t-a)/(b-a))*(1-sm((t-c)/(d-c))),-8*(np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2+np.sin(np.pi*np.clip((t-c)/(d-c),0,1))**2)]])
 return np.zeros((2,2))
class Actor(old.Actor):
 def __init__(self,root,i):
  super().__init__(root,i);self.legs=LEGS[i]-[i%3*477,i//3*537];weights=[];cx=np.mean(self.legs[:,0,0]);right=sm((V[:,0]-(cx-55))/110)
  for k,j in enumerate(self.legs):
   hip,knee,ankle=j;w=right if k else 1-right;active=sm((V[:,1]-hip[1]+15)/75);shin=sm((V[:,1]-hip[1])/(knee[1]-hip[1]));foot=sm((V[:,1]-knee[1])/(ankle[1]-knee[1]));weights.extend([w*active*(1-shin),w*active*shin*(1-foot),w*active*shin*foot])
  self.weights=np.array(weights).T;self.bodyweight=1-self.weights.sum(1)
 def setup(self,action):
  self.action=action;self.end=old.END if action=='signature' else P[action][-1][0];self.curve=old.C[self.i] if action=='signature' else PchipInterpolator(np.array(P[action])[:,0],np.array(P[action])[:,1:],axis=0)
 def state6(self,t):
  p=self.curve(t);c,b=old.C[self.i],old.BC;old.C[self.i]=lambda _:p
  if self.i==3 and self.action!='signature':old.BC=lambda _:old.B[0,1:]
  try:st=super().state(t if self.action=='signature' else 0.)
  finally:old.C[self.i]=c;old.BC=b
  p,mats,shapes,pts,*_=st;y,x,d=old.body_rows(p);body=V+np.stack([np.interp(V[:,1],y,x),np.interp(V[:,1],y,d)],1);out=body*self.bodyweight[:,None];feet=footpath(self.action,t,self.i);joints=[];err=0.
  for k,j in enumerate(self.legs):
   hip=old.anchor(j[0],p);m,n,q,knee,e=ik(j,hip,j[2]+feet[k]);err=max(err,e)
   for u,part in enumerate([V+hip-j[0],V+knee-j[1],V+q-j[2]]):out+=part*self.weights[:,k*3+u,None]
   joints.extend([hip,knee,q])
  # Continuous blend, fixed per clip to avoid snapping if the mesh approaches a fold.
  out=body+(out-body)*1.0;quality=float(np.min(area(out)/RA));assert quality>.08,(self.i,self.action,t,quality)
  return st,out,np.concatenate([pts,out+OFF,np.array(joints)+OFF]),err,quality
 def image(self,state):
  st,mesh,*_=state;p,mats,shapes,*_=st;w,h=round(637*S),round(577*S);mx,my=maps((mesh+OFF)*S,V,TRI,w,h);im=Image.fromarray(cv2.remap(self.body,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT))
  for img,m in zip([z for pair in self.arms for z in pair],mats):
   mat=m[:2].copy();mat[:,2]+=OFF;mat*=S;im.alpha_composite(Image.fromarray(cv2.warpAffine(img,mat,im.size,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)))
  d=ImageDraw.Draw(im,'RGBA')
  for k,p,c,ww in shapes:
   xy=[tuple(x) for x in p*S];ww=max(1,round(ww*S))
   if k=='poly':d.polygon(xy,fill=c,outline='#404752',width=ww)
   elif k=='ellipse':d.ellipse(xy,outline=c,width=ww)
   else:d.line(xy,fill=c,width=ww,joint='curve')
  return im

def schedule(a,action):
 a.setup(action);ts=np.linspace(0,a.end,math.ceil(a.end*180)+1);clock=[0.];prev=None
 for t in ts:
  st=a.state6(t);p=st[2];step=0 if prev is None else np.linalg.norm(p-prev,axis=1).max();clock.append(clock[-1]+max(ts[1]-ts[0],step/(LIMIT*FPS*.90)));prev=p
 clock=np.array(clock[1:]);clock-=clock[0];n=math.ceil(clock[-1]*FPS)+1;timeline=np.interp(np.linspace(0,clock[-1],n),clock,ts);states=[a.state6(t) for t in timeline];move=max(float(np.linalg.norm(b[2]-c[2],axis=1).max()) for c,b in zip(states,states[1:]));assert move<=LIMIT+1e-6,(a.i,action,move)
 return states,dict(role=IDS[a.i],action=action,frames=n,max_move=move,min_area_ratio=min(s[4] for s in states),max_leg_reach_error=max(s[3] for s in states))
def main():
 p=argparse.ArgumentParser();p.add_argument('--parts',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--group',choices=['signature','walk','dodge','blade','thrust'],required=True);p.add_argument('--verify-only',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);cv2.setNumThreads(1);actors=[Actor(a.parts,i) for i in range(6)];g=a.group;actions=['overhead','idle','idle','idle','rising','idle'] if g=='blade' else ['thrust','idle','idle','idle','thrust','idle'] if g=='thrust' else [g]*6;tracks=[];report=[]
 for actor,action in zip(actors,actions):
  st,r=schedule(actor,action);tracks.append(st);report.append(r);print(r,flush=True)
 n=max(map(len,tracks));(a.out/(g+'.json')).write_text(json.dumps(dict(fps=FPS,frames=n,tracks=report),indent=2));
 if a.verify_only:return
 W,H=1280,880;f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21);smf=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
 proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(a.out/(g+'.mp4'))],stdin=subprocess.PIPE)
 for j in range(n):
  im=Image.new('RGB',(W,H),'#1d222a');d=ImageDraw.Draw(im);d.text((20,12),'CLAUSUS / MOTION LAB 06',font=f,fill='#edc98e');d.text((20,42),g.upper()+'  /  INDEPENDENT CLOCKS  /  LEG IK + WEIGHTED MESH',font=smf,fill='#c3cad4')
  for i,(actor,tr) in enumerate(zip(actors,tracks)):
   x=20+i%3*420;y=68+i//3*400;d.rounded_rectangle((x,y,x+400,y+385),radius=7,fill='#343a45',outline='#5c6571');d.text((x+12,y+10),IDS[i].upper()+' / '+actions[i].upper(),font=f,fill='#eccc98');layer=actor.image(tr[min(j,len(tr)-1)]);im.paste(layer,(x+(400-layer.width)//2,y+34),layer)
  if j==n//2:im.save(a.out/(g+'.png'))
  proc.stdin.write(im.tobytes())
 proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':main()
