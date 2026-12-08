"""Six-role 2D motion study, static textures only. Continuous body lattice + articulated arms.
Not anatomy-complete: lower body is a constrained mesh, not separate leg bones.
"""
import argparse, math, json, subprocess
from pathlib import Path
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
IDS=['apex','vanguard','priest','ranger','shadowblade','arcanist']
NAMES=['APEX / SLASH','VANGUARD / BRACE','PRIEST / BLESSING','RANGER / RELEASE','SHADOWBLADE / CUT','ARCANIST / INVOKE']
JOINTS=[[[[188,107],[142,157],[105,214]],[[283,121],[321,163],[359,215]]],[[[661,103],[613,159],[580,213]],[[771,112],[807,155],[843,215]]],[[[1146,114],[1105,175],[1068,222]],[[1222,121],[1270,180],[1321,224]]],[[[181,645],[139,695],[106,745]],[[291,651],[333,705],[368,752]]],[[[676,655],[628,711],[589,761]],[[744,658],[790,712],[834,761]]],[[[1117,640],[1080,709],[1059,758]],[[1245,648],[1288,712],[1325,757]]]]
# t, pelvis x/y, torso lean, two shoulders/elbows, wrist orientation.
KEYS=[
[[0,0,0,0,0,0,0,0,0],[.55,-12,13,-7,45,22,-12,10,-28],[.93,-19,17,-11,78,29,-21,12,-45],[1.12,21,8,12,-21,16,-23,15,25],[1.42,25,13,9,-28,8,-14,9,15],[2.35,0,0,0,0,0,0,0,0]],
[[0,0,0,0,0,0,0,0,0],[.58,-10,17,-4,10,19,-49,-25,0],[1.05,-14,23,-7,8,25,-54,-30,0],[1.18,-23,26,-10,3,15,-42,-19,0],[1.43,-8,18,-3,8,22,-49,-24,0],[2.35,0,0,0,0,0,0,0,0]],
[[0,0,0,0,0,0,0,0,0],[.6,-3,5,-2,22,10,-26,-13,0],[1.2,4,1,2,37,18,-41,-17,0],[1.68,4,1,2,37,18,-41,-17,0],[2.35,0,0,0,0,0,0,0,0]],
[[0,0,0,0,0,0,0,0,0],[.55,-11,8,-5,36,23,-35,-6,0],[1.08,-17,10,-7,57,38,-50,-5,0],[1.38,-17,10,-7,57,38,-50,-5,0],[1.5,-9,8,-3,22,12,-50,-5,0],[2.35,0,0,0,0,0,0,0,0]],
[[0,0,0,0,0,0,0,0,0],[.55,-15,20,-10,38,30,-22,-15,-30],[.89,-22,25,-13,53,32,-30,-16,-35],[1.09,24,12,13,-32,8,29,-7,30],[1.34,25,19,10,-20,12,17,-8,14],[2.35,0,0,0,0,0,0,0,0]],
[[0,0,0,0,0,0,0,0,0],[.65,-4,8,-2,25,12,-23,-10,0],[1.12,3,1,2,44,16,-43,-12,0],[1.75,3,1,2,44,16,-43,-12,0],[2.35,0,0,0,0,0,0,0,0]]]

def sample(keys,t):
    k=np.array(keys,float);t=t%2.7;i=min(len(k)-2,max(0,np.searchsorted(k[:,0],t,side='right')-1));u=np.clip((t-k[i,0])/(k[i+1,0]-k[i,0]),0,1);u=u*u*(3-2*u);return k[i,1:]*(1-u)+k[i+1,1:]*u

def rot(a,p):
    a=math.radians(a);c,s=math.cos(a),math.sin(a);r=np.array([[c,-s],[s,c]]);return np.vstack([np.column_stack([r,p-r@p]),[0,0,1]])
def tr(m,p):return m[:2,:2]@p+m[:2,2]
def body_rows(pose):
    dx,dy,lean=pose[:3];ys=np.array([0,80,120,200,265,345,425,475,536],float)
    xoff=np.array([dx+lean*1.9,dx+lean*1.9,dx+lean*1.4,dx+lean*.6,dx,dx*.55,dx*.18,0,0]);yoff=np.array([dy,dy,dy,dy,dy,dy*.62,dy*.2,0,0]);return ys,xoff,yoff

def anchor(p,pose):
    ys,xs,dy=body_rows(pose);return np.array([p[0]+np.interp(p[1],ys,xs),p[1]+np.interp(p[1],ys,dy)])

class Actor:
    def __init__(self,root,i):
        self.i=i;self.body=np.array(Image.open(root/f'{IDS[i]}-body.png').convert('RGBA'));self.j=np.array(JOINTS[i],float)-[i%3*477,i//3*537];self.arms=[[np.array(Image.open(root/f'{IDS[i]}-arm{s}-{p}.png').convert('RGBA')) for p in ('upper','forearm')] for s in range(2)];self.yy,self.xx=np.mgrid[0:577,0:637].astype(np.float32)
    def frame(self,t):
        pose=sample(KEYS[self.i],t);ys,xs,dy=body_rows(pose);src_y=np.interp(self.yy-15,ys+dy,ys,left=-50,right=590);src_x=self.xx-80-np.interp(src_y,ys,xs);body=cv2.remap(self.body,src_x.astype('float32'),src_y.astype('float32'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT);im=Image.fromarray(body);hands=[]
        for s,(up,lo) in enumerate(self.arms):
            p,e,w=self.j[s];m=rot(pose[3+2*s]+pose[2]*.25,p);m[:2,2]+=anchor(p,pose)-p;n=m@rot(pose[4+2*s],e);hands.append((tr(n,w)+[80,15],n))
            for layer,z in [(up,m),(lo,n)]:
                mat=z[:2].copy();mat[:,2]+=[80,15];im.alpha_composite(Image.fromarray(cv2.warpAffine(layer,mat,(637,577),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)))
        d=ImageDraw.Draw(im,'RGBA')
        def sword(s,L):
            h,m=hands[s];a=math.radians(pose[7]);v=m[:2,:2]@np.array([-.74,.67] if s==0 else [.74,.67]);v=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])@v;per=np.array([-v[1],v[0]]);q=h+v*9;tip=q+v*L
            d.polygon([tuple(x) for x in [q+per*5,tip-v*12+per*3,tip,tip-v*12-per*3,q-per*5]],fill='#b5c1ce',outline='#353d4b');d.line([tuple(q),tuple(tip)],fill='#f0ede0',width=2);d.line([tuple(q-per*11),tuple(q+per*11)],fill='#b99b67',width=4);d.line([tuple(h-v*13),tuple(q)],fill='#5d4134',width=6)
        if self.i==0:sword(0,132)
        elif self.i==4:sword(0,65);sword(1,65)
        elif self.i==1:
            h,m=hands[1];pts=np.array([[-36,-60],[36,-60],[40,25],[0,68],[-40,25]])+h;d.polygon([tuple(x) for x in pts],fill='#566578',outline='#c2a574',width=4);d.ellipse((h[0]-10,h[1]-10,h[0]+10,h[1]+10),fill='#d2b67b')
        elif self.i==3:
            h,m=hands[1];v=np.array([0.,-1.]);b=np.array([1.,0.]);pts=[h+v*(91*math.cos(q))+b*(30*math.sin(q)-30) for q in np.linspace(0,math.pi,32)];d.line([tuple(x) for x in pts],fill='#c1a16f',width=4);pull=hands[0][0] if .75<t%2.7<1.48 else (pts[0]+pts[-1])/2;d.line([tuple(pts[0]),tuple(pull),tuple(pts[-1])],fill='#e7dfc8',width=2)
        else:
            h,m=hands[0 if self.i==2 else 1];v=np.array([-.08,-1.]);q=h+v*118;d.line([tuple(h-v*110),tuple(q)],fill='#8b6b47',width=6);d.ellipse((q[0]-15,q[1]-15,q[0]+15,q[1]+15),outline='#dfbf82',width=4);d.ellipse((q[0]-6,q[1]-6,q[0]+6,q[1]+6),fill='#a6b9d3')
        return im

def verify():
    minstep=999
    for keys in KEYS:
        for t in np.linspace(0,2.7,271):
            pose=sample(keys,t);ys,xs,dy=body_rows(pose);assert np.allclose(anchor([150,510],pose),[150,510]);minstep=min(minstep,float(np.min(np.diff(ys+dy))))
    assert minstep>0
    return dict(samples=6*271,sole_row_fixed=True,min_vertical_knot_spacing=minstep)

def main():
    p=argparse.ArgumentParser();p.add_argument('--parts',type=Path);p.add_argument('--out',type=Path);p.add_argument('--verify-only',action='store_true');a=p.parse_args()
    report=verify()
    if a.verify_only:print(json.dumps(report));return
    if a.parts is None or a.out is None:p.error('--parts and --out required for rendering')
    a.out.mkdir(parents=True,exist_ok=True);cv2.setNumThreads(1);actors=[Actor(a.parts,i) for i in range(6)];font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15);W,H=1440,1000;fps=30;n=81
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(a.out/'party-v04.mp4')],stdin=subprocess.PIPE)
    for f in range(n):
        t=f/fps;im=Image.new('RGB',(W,H),'#20252d');d=ImageDraw.Draw(im);d.text((24,15),'CLAUSUS / PARTY MOTION 04',font=font,fill='#efce96');d.text((25,49),'BODY WEIGHT SHIFT + ARTICULATED ARMS / NO VFX / PROTOTYPE',font=small,fill='#bdc4cb')
        for i,actor in enumerate(actors):
            x=24+i%3*474;y=82+i//3*449;d.rounded_rectangle((x,y,x+448,y+430),radius=8,fill='#323944',outline='#59616b');d.text((x+14,y+12),NAMES[i],font=font,fill='#efce96');layer=actor.frame(t);layer.thumbnail((418,382),Image.Resampling.LANCZOS);im.paste(layer,(x+(448-layer.width)//2,y+40),layer)
        if f in (0,27,34,42):im.save(a.out/f'frame-{f:03}.png')
        proc.stdin.write(im.tobytes())
    proc.stdin.close();assert proc.wait()==0
    report.update(actors=6,frames=n,fps=fps,method='continuous torso/hip/knee-row deformation + rigid arm chains',status='rough, not full skeleton')
    (a.out/'report.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
