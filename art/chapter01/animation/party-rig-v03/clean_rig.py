"""Static AI model atlas -> alpha cutouts -> rigid two-joint arm FK. No generated motion frames.
Use --atlas with the reassembled 1432x1074 static asset; open-hand models, placeholder weapons.
"""
import argparse, json, math, subprocess, hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
NAMES=["Apex / Sword","Vanguard / Brace","Priest / Blessing","Ranger / Draw","Shadowblade / Strike","Arcanist / Invocation"]
IDS=["apex","vanguard","priest","ranger","shadowblade","arcanist"]
JOINTS=[[[[188,107],[142,157],[105,214]],[[283,121],[321,163],[359,215]]],[[[661,103],[613,159],[580,213]],[[771,112],[807,155],[843,215]]],[[[1146,114],[1105,175],[1068,222]],[[1222,121],[1270,180],[1321,224]]],[[[181,645],[139,695],[106,745]],[[291,651],[333,705],[368,752]]],[[[676,655],[628,711],[589,761]],[[744,658],[790,712],[834,761]]],[[[1117,640],[1080,709],[1059,758]],[[1245,648],[1288,712],[1325,757]]]]
ARM_POLYS=[[[[186,78],[211,94],[207,124],[178,159],[155,197],[136,245],[88,275],[64,239],[99,169],[145,110]],[[279,93],[310,99],[339,145],[388,223],[393,269],[354,273],[335,230],[306,196],[280,162],[270,131]]],[[[653,72],[686,83],[695,109],[668,148],[633,193],[615,243],[569,279],[546,242],[580,162],[620,111]],[[761,85],[786,88],[817,129],[864,217],[878,265],[835,280],[815,238],[789,198],[765,152],[747,119]]],[[[1131,91],[1160,95],[1168,125],[1147,180],[1122,217],[1079,266],[1035,267],[1037,226],[1076,169],[1100,126]],[[1211,91],[1235,94],[1252,128],[1284,175],[1344,229],[1347,267],[1307,275],[1271,227],[1241,213],[1217,170],[1205,132]]],[[[172,611],[208,621],[206,652],[176,688],[155,730],[135,780],[82,801],[69,772],[101,702],[141,651]],[[282,620],[308,624],[339,668],[383,733],[404,791],[365,806],[340,765],[319,725],[290,686],[278,657]]],[[[663,624],[697,635],[699,663],[668,702],[644,741],[610,791],[563,811],[553,779],[587,714],[627,674]],[[735,632],[758,630],[790,672],[829,725],[866,789],[836,812],[811,776],[779,738],[751,702],[732,664]]],[[[1105,611],[1140,614],[1146,642],[1136,684],[1115,735],[1089,772],[1052,808],[1035,785],[1038,744],[1054,690],[1083,644]],[[1230,620],[1262,620],[1288,654],[1312,692],[1350,768],[1357,805],[1323,809],[1301,769],[1260,748],[1241,704],[1225,667]]]]
KEYS=[[[0,0,0,0,0,0],[0.5,28,17,-12,15,0],[0.95,62,38,-18,25,15],[1.1,5,7,-25,20,-12],[1.4,-20,14,-12,12,-18],[2.2,0,0,0,0,0]],[[0,0,0,0,0,0],[0.5,8,25,-28,-40,0],[1,8,30,-50,-28,0],[1.14,3,16,-34,-17,5],[1.3,8,30,-48,-25,0],[2.2,0,0,0,0,0]],[[0,0,0,0,0,0],[0.6,20,12,-25,-15,0],[1.15,32,18,-36,-20,0],[1.6,32,18,-36,-20,0],[2.2,0,0,0,0,0]],[[0,0,0,0,0,0],[0.5,45,20,-35,-5,0],[1.05,57,44,-55,0,0],[1.4,57,44,-55,0,0],[1.52,30,9,-55,0,0],[2.2,0,0,0,0,0]],[[0,0,0,0,0,0],[0.5,30,40,-30,-15,0],[0.9,50,35,-38,-20,10],[1.08,-30,8,28,0,-30],[1.35,-15,12,18,-5,-10],[2.2,0,0,0,0,0]],[[0,0,0,0,0,0],[0.5,22,12,-22,-8,0],[1.1,38,15,-38,-10,0],[1.65,38,15,-38,-10,0],[2.2,0,0,0,0,0]]]
def rot(a,p):
    a=math.radians(a);c,s=math.cos(a),math.sin(a);r=np.array([[c,-s],[s,c]]);return np.vstack([np.column_stack([r,p-r@p]),[0,0,1]])
def tr(m,p):return m[:2,:2]@p+m[:2,2]
def sample(keys,t):
    t=t%2.8;k=np.array(keys,float);i=min(len(k)-2,max(0,np.searchsorted(k[:,0],t,side='right')-1));u=np.clip((t-k[i,0])/(k[i+1,0]-k[i,0]),0,1);u=u*u*(3-2*u);return k[i,1:]*(1-u)+k[i+1,1:]*u
class Actor:
    def __init__(self,img,i,out):
        self.i=i;self.name=NAMES[i];x0=i%3*477;y0=i//3*537;off=np.array([x0,y0]);self.j=np.array(JOINTS[i],float)-off
        rgb=np.array(img.crop((x0,y0,x0+477,y0+537)).convert('RGB'));r,g,b=rgb.transpose(2,0,1).astype(np.int16);dominance=g-np.maximum(r,b);a=(255*np.clip((65-dominance)/43,0,1)).astype('uint8');a[(g>90)&(dominance>60)]=0
        edge=(dominance>16)&(a<255);rgb[:,:,1][edge]=np.minimum(g,np.minimum(255,np.maximum(r,b)+14))[edge].astype(np.uint8);self.src=np.dstack([rgb,a]);self.dim=(477,537);self.arms=[];body=self.src.copy();yy,xx=np.mgrid[:537,:477];points=np.stack([xx,yy],-1)
        for side in range(2):
            p,e,w=self.j[side];poly=np.array(ARM_POLYS[i][side])-off;mask=np.zeros((537,477),np.uint8);cv2.fillPoly(mask,[poly.astype(np.int32)],255)
            axis=(w-p)/np.linalg.norm(w-p);along=((points-e)*axis).sum(-1);shoulder=np.linalg.norm(points-p,axis=-1);whole=(mask>0)&(a>0)
            upper=self.src.copy();upper[:,:,3][~(whole&(along<12))]=0;lower=self.src.copy();lower[:,:,3][~(whole&(along>-12))]=0
            body[:,:,3][whole&(shoulder>19)]=0;self.arms.append((upper,lower))
            Image.fromarray(upper).save(out/f'{IDS[i]}-arm{side}-upper.png');Image.fromarray(lower).save(out/f'{IDS[i]}-arm{side}-forearm.png')
        self.body=body;Image.fromarray(self.src).save(out/f'{IDS[i]}-master.png');Image.fromarray(body).save(out/f'{IDS[i]}-body.png')
    def frame(self,t):
        ang=sample(KEYS[self.i],t);out=Image.new('RGBA',(617,577));out.alpha_composite(Image.fromarray(self.body),(70,20));hands=[]
        for side,(up,low) in enumerate(self.arms):
            p,e,w=self.j[side];m=rot(ang[side*2],p);n=m@rot(ang[side*2+1],e);hands.append((tr(n,w)+[70,20],n))
            for a,z in [(up,m),(low,n)]:
                m2=z[:2].copy();m2[:,2]+=[70,20];out.alpha_composite(Image.fromarray(cv2.warpAffine(a,m2,(617,577),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)))
        d=ImageDraw.Draw(out,'RGBA')
        def sword(side,length):
            hand,n=hands[side];v=n[:2,:2]@np.array([-0.74,0.67] if side==0 else [.74,.67]);theta=math.radians(ang[4]);v=np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]])@v;per=np.array([-v[1],v[0]]);h=hand+v*12;end=h+v*length;pts=[h+per*5,end-v*9+per*3,end,end-v*9-per*3,h-per*5];d.polygon([tuple(x) for x in pts],fill='#ced8df',outline='#404b58');d.line([tuple(h),tuple(end)],fill='#f6f5eb',width=2);d.line([tuple(h-per*11),tuple(h+per*11)],fill='#b48c56',width=4);d.line([tuple(h-v*20),tuple(h)],fill='#4a3831',width=7)
        def staff(side):
            hand,n=hands[side];v=n[:2,:2]@np.array([0.,-1.]);v=v*.35+np.array([0.,-.65]);v=v/np.linalg.norm(v);end=hand+v*112;tail=hand-v*105;d.line([tuple(tail),tuple(end)],fill='#5f4834',width=7);d.line([tuple(tail+np.array([2,0])),tuple(end+np.array([2,0]))],fill='#d6af72',width=2);x,y=end;d.ellipse((x-16,y-16,x+16,y+16),outline='#d9b675',width=4);d.ellipse((x-7,y-7,x+7,y+7),fill='#a5bad8')
        if self.i==0:sword(0,126)
        elif self.i==1:
            hand,n=hands[1];pts=np.array([[-34,-58],[34,-58],[37,25],[0,64],[-37,25]])+hand;d.polygon([tuple(p) for p in pts],fill='#5e6a7e',outline='#ceb285',width=4);d.line([tuple(hand+[-25,0]),tuple(hand+[25,0])],fill='#b5a07b',width=3);d.ellipse((hand[0]-9,hand[1]-9,hand[0]+9,hand[1]+9),fill='#c4ae83')
        elif self.i in (2,5):staff(0 if self.i==2 else 1)
        elif self.i==3:
            h,n=hands[1];a=n[:2,:2]@np.array([0.,-1.]);b=np.array([-a[1],a[0]]);p=[h+a*(95*math.cos(q))+b*(35*math.sin(q)-35) for q in np.linspace(0,math.pi,35)];d.line([tuple(x) for x in p],fill='#b39467',width=5);pull=hands[0][0] if .75<t%2.8<1.50 else (p[0]+p[-1])/2;d.line([tuple(p[0]),tuple(pull),tuple(p[-1])],fill='#e0d9c5',width=2)
        else:sword(0,60);sword(1,60)
        return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--atlas',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--frames',type=int,default=168);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);cv2.setNumThreads(1);img=Image.open(a.atlas);assert img.size==(1432,1074);actors=[Actor(img,i,a.out) for i in range(6)];font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',26);sm=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16);W,H=1440,1000
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(a.out/'six-character-rig.mp4')],stdin=subprocess.PIPE)
    for f in range(a.frames):
        t=f/30;im=Image.new('RGB',(W,H),'#20252d');d=ImageDraw.Draw(im);d.text((24,16),'CLAUSUS / PARTY ANIMATION LAB 03',font=font,fill='#efce96');d.text((25,53),'STATIC CHARACTER ASSETS  /  COMPUTED JOINT MOTION  /  EQUIPMENT PROXIES',font=sm,fill='#b8c4d0')
        for i,actor in enumerate(actors):
            x=24+i%3*474;y=87+i//3*449;d.rounded_rectangle((x,y,x+448,y+430),radius=8,fill='#343b45',outline='#59616b');d.text((x+14,y+12),NAMES[i],font=font,fill='#efce96');layer=actor.frame(t);layer.thumbnail((405,375),Image.Resampling.LANCZOS);im.paste(layer,(x+(448-layer.width)//2,y+42),layer)
        if f in (0,28,33,42):im.save(a.out/f'frame-{f:03}.png')
        p.stdin.write(im.tobytes())
    p.stdin.close();assert p.wait()==0
    report=dict(source_sha256=hashlib.sha256(a.atlas.read_bytes()).hexdigest(),source_size=list(img.size),actors=IDS,frames=a.frames,fps=30,method='FK with separate upper/lower arm textures and rigid weapon proxies',status='rough; not gameplay or final animation')
    (a.out/'report.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
if __name__=='__main__':main()
