"""Offline native 1080p60 tactical cinema. Visual interpolation only; discrete game
facts are always taken from the previous exact tick. No AI or combat changes."""
import argparse, math, bisect, wave, subprocess, random, json
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
from cinematic_capture import load
W,H,FPS=1920,1080,60
BOX=(38,134,1458,1018)
COL={"claw":(255,166,93),"rupture":(255,113,54),"lance":(106,218,255),"collapse":(233,103,255),"cataclysm":(255,57,107),"summon":(132,218,122),"ritual":(202,155,255),"shield":(125,221,255),"heal":(117,245,167),"death":(224,111,116)}
LABEL={"claw":"碎骨重爪","rupture":"地脈裂爆","lance":"蝕界光束","collapse":"斷陣坍縮","cataclysm":"全域蝕界天災","summon":"深淵孵化","ritual":"破界儀式・脈衝","shield":"重盾承擊","heal":"戰地治癒","death":"隊員陣亡"}
FONT=Path("godot_client/fonts/NotoSansCJKtc-Regular.otf")
@lru_cache(None)
def font(size):return ImageFont.truetype(str(FONT),size)
def text(d,xy,value,size=20,fill=(225,235,239),anchor=None):
    d.text(xy,str(value),font=font(size),fill=fill,anchor=anchor)
def clamp(x,a=0,b=1):return max(a,min(b,x))
def mix(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
def rgba(c,a):return (*c,int(clamp(a,0,255)))
def stamp(d,p,r,c,width=2):d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),outline=c,width=width)
def circle(d,p,r,c):d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),fill=c)
def line(d,a,b,c,w=2):d.line((a,b),fill=c,width=w)
def polygon(d,p,r,n,angle,c,width=2):
    pts=[(p[0]+r*math.cos(angle+2*math.pi*i/n),p[1]+r*math.sin(angle+2*math.pi*i/n)) for i in range(n)]
    d.line(pts+[pts[0]],fill=c,width=width)
def bar(d,x,y,w,h,v,c):
    d.rounded_rectangle((x,y,x+w,y+h),radius=h//2,fill=(38,48,65))
    if v>0:d.rounded_rectangle((x,y,x+max(1,w*clamp(v)),y+h),radius=h//2,fill=c)
def clock(t):
    s=t/10;return f"{int(s//60):02d}:{s%60:04.1f}"
def timeline(frames,zones):
    # Preserve chronology. Slow selected true attacks and every ritual/cataclysm.
    end=frames[-1]["tick"];windows=[];seen=set();events=[];pulses=0
    for i,f in enumerate(frames):
        if i and len(f["pulses"])>len(frames[i-1]["pulses"]):
            events.append((i,"ritual"));windows.append((max(0,i-35),min(end,i+24),1.35))
        if i and f["alive"]<frames[i-1]["alive"]:
            events.append((i,"death"));windows.append((max(0,i-12),min(end,i+12),2))
        if i and f["events"].get("shield_intercept",0)>frames[i-1]["events"].get("shield_intercept",0) and "shield" not in seen:
            events.append((i,"shield"));windows.append((max(0,i-12),min(end,i+12),1.8));seen.add("shield")
        if i and f["events"].get("healed",0)>frames[i-1]["events"].get("healed",0) and "heal" not in seen:
            events.append((i,"heal"));windows.append((max(0,i-12),min(end,i+10),2));seen.add("heal")
    for z in zones.values():
        k=z["kind"];i=z["due"]
        if i>end or frames[i]["events"].get(k+"_release",0)<=frames[max(0,i-1)]["events"].get(k+"_release",0):continue
        if k=="cataclysm" or k not in seen:
            events.append((i,k));windows.append((max(0,i-(65 if k=="cataclysm" else 22)),min(end,i+15),2 if k=="cataclysm" else 1.8));seen.add(k)
    marks=sorted({0,end,*[x for a,b,_ in windows for x in (a,b)]})
    segments=[];elapsed=0
    for a,b in zip(marks,marks[1:]):
        speed=min([sp for lo,hi,sp in windows if lo<=a and hi>=b] or [28])
        duration=(b-a)/10/speed
        segments.append((elapsed,elapsed+duration,a,b,speed));elapsed+=duration
    return segments,sorted(events),elapsed
def sample(frames,t):
    i=min(len(frames)-1,max(0,int(t)));a=frames[i];b=frames[min(i+1,len(frames)-1)];u=t-i
    # Only actual position trajectories interpolated; no phantom damage or resurrection.
    positions={}
    for cid,row in a["actors"].items():
        q=b["actors"].get(cid,row)
        if abs(row[0]-q[0])+abs(row[1]-q[1])<=2:positions[cid]=(row[0]+(q[0]-row[0])*u,row[1]+(q[1]-row[1])*u)
        else:positions[cid]=tuple(row[:2])
    return a,positions
class Scene:
    def __init__(self,header,frames,zones):
        self.h=header;self.frames=frames;self.zones=zones
        self.field=header["field"];self.scale=min((BOX[2]-BOX[0])/self.field[2],(BOX[3]-BOX[1])/self.field[3])
        self.origin=(BOX[0]+((BOX[2]-BOX[0])-self.field[2]*self.scale)/2,BOX[1]+((BOX[3]-BOX[1])-self.field[3]*self.scale)/2)
        self.rect=(int(self.origin[0]),int(self.origin[1]),int(self.origin[0]+self.scale*self.field[2]),int(self.origin[1]+self.scale*self.field[3]))
        self.base=self.background();self.masks={};self.releases={};self.hp_events=[];self.special=[]
        for i in range(1,len(frames)):
            a,b=frames[i-1],frames[i]
            if a["cast"] is not None and a["cast"]!=b["cast"]:
                z=zones[a["cast"]];k=z["kind"]
                if b["events"].get(k+"_release",0)>a["events"].get(k+"_release",0):self.releases[i]=(k,z)
            if len(b["pulses"])>len(a["pulses"]):
                p=a["focus"] or hcenter(header);self.releases[i]=("ritual",{"center":p,"origin":p,"damage":b["pulses"][-1]})
            for cid,row in a["actors"].items():
                q=b["actors"].get(cid);hp=q[2] if q else (0 if cid in b["corpses"] else row[2])
                if hp!=row[2]:self.hp_events.append((i,cid,row[0:2],hp-row[2]))
            for key,k in (("shield_intercept","shield"),("healed","heal")):
                if b["events"].get(key,0)>a["events"].get(key,0):self.special.append((i,k))
        self.release_ticks=sorted(self.releases);self.hp_ticks=[x[0] for x in self.hp_events];self.special_ticks=[x[0] for x in self.special]
    def point(self,p):return (self.origin[0]+(p[0]-self.field[0]+.5)*self.scale,self.origin[1]+(p[1]-self.field[1]+.5)*self.scale)
    def inside(self,p):return self.rect[0]<=p[0]<=self.rect[2] and self.rect[1]<=p[1]<=self.rect[3]
    def background(self):
        im=Image.new("RGB",(W,H),(10,17,28));d=ImageDraw.Draw(im)
        x0,y0,x1,y1=self.rect
        d.rectangle(self.rect,fill=(23,43,46),outline=(65,100,108),width=2)
        rng=random.Random(43)
        for x in range(self.field[2]):
            for y in range(self.field[3]):
                p=self.point((self.field[0]+x,self.field[1]+y));s=self.scale/2
                c=(24+rng.randrange(0,8),43+rng.randrange(0,9),44+rng.randrange(0,8))
                d.rectangle((p[0]-s,p[1]-s,p[0]+s,p[1]+s),fill=c)
        for i in range(0,self.field[2]+1,8):
            x=x0+i*self.scale;line(d,(x,y0),(x,y1),(46,68,70),1)
        for j in range(0,self.field[3]+1,8):
            y=y0+j*self.scale;line(d,(x0,y),(x1,y),(46,68,70),1)
        for q in self.h["terrain"]:
            p=self.point(q)
            if self.inside(p):
                d.rounded_rectangle((p[0]-7,p[1]-7,p[0]+7,p[1]+7),radius=3,fill=(73,94,93),outline=(114,137,130),width=2)
        for q in self.h["shelters"]:
            p=self.point(q);polygon(d,p,self.scale*4,4,0,(100,159,133),2)
            text(d,(p[0],p[1]-self.scale*4-5),"掩體",14,(161,211,183),"ms")
        d.rectangle((1478,134,1883,1018),fill=(16,25,40),outline=(51,70,88),width=2)
        text(d,(42,28),"CLAUSUS",45,(231,219,194))
        text(d,(295,41),"｜ 蝕界古龍・討伐紀實",32)
        text(d,(1880,37),"CINEMATIC REPLAY   /   DEV.43",23,(149,173,190),"ra")
        text(d,(43,91),"全戰場戰術觀察   •   原始戰鬥 10 Hz   •   1080p / 60 FPS",19,(141,173,185))
        text(d,(1878,91),"AI 自主戰鬥｜後期特效",19,(141,173,185),"ra")
        return im
    def mask(self,z):
        key=z["start"]
        if key not in self.masks:
            # Exact recorded preview cells, cropped to view. Alpha layer only.
            mask=Image.new("L",(W,H));d=ImageDraw.Draw(mask);s=self.scale/2
            for q in z["cells"]:
                p=self.point(q)
                if self.inside(p):d.rectangle((int(p[0]-s),int(p[1]-s),int(p[0]+s),int(p[1]+s)),fill=255)
            self.masks[key]=mask
        return self.masks[key]
    def rune(self,d,p,r,progress,t,c):
        if progress<=0:return
        a=rgba(c,120+100*progress)
        d.arc((p[0]-r,p[1]-r,p[0]+r,p[1]+r),-90,-90+360*progress,fill=a,width=3)
        polygon(d,p,r*.78,3,t*.035,a,2)
        polygon(d,p,r*.54,4,-t*.026,a,1)
    def frame(self,t,speed):
        f,pos=sample(self.frames,t);im=self.base.copy();d=ImageDraw.Draw(im,"RGBA")
        # Ritual retains the exact node/core progress, even while interrupted.
        center=self.point(self.h["center"]);anchors=[self.point(q) for q in self.h["anchors"]];progress=f["work"]/self.h["work_max"];c=COL["ritual"]
        for i,p in enumerate(anchors):
            u=f["nodes"][i]/self.h["node_max"];q=anchors[(i+1)%len(anchors)]
            stamp(d,p,16,rgba(c,75),1);self.rune(d,p,16,u,t,c)
            if u>0:line(d,p,(p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u),rgba(c,105),2)
            if progress>0:line(d,p,(p[0]+(center[0]-p[0])*progress,p[1]+(center[1]-p[1])*progress),rgba(c,75 if f["paused"] else 145),2)
        for radius in (22,15,8):
            r=radius*self.scale
            if progress>0:d.arc((center[0]-r,center[1]-r,center[0]+r,center[1]+r),-90+t*.09,-90+t*.09+360*progress,fill=rgba(c,155),width=3)
        if progress>0:
            polygon(d,center,12*self.scale*progress,6,t*.008,rgba(c,160),2)
            polygon(d,center,9*self.scale*progress,3,-t*.012,rgba(c,170),2)
        if f["cast"] is not None:
            z=self.zones[f["cast"]];k=z["kind"];c=COL[k];u=clamp((t-z["start"])/max(1,z["due"]-z["start"]));p=self.point(z["center"]);o=self.point(z["origin"])
            im.paste(c,(0,0,W,H),self.mask(z).point(lambda a: int(a*(.09+.23*u))))
            d=ImageDraw.Draw(im,"RGBA")
            if k=="lance":
                line(d,o,p,rgba(c,180),5);line(d,o,p,rgba((220,248,255),210),2)
                for n in range(1,6):
                    a=n/6;v=(o[0]+(p[0]-o[0])*a,o[1]+(p[1]-o[1])*a);stamp(d,v,8+3*math.sin(t*.4+n),rgba(c,160),2)
            elif k=="cataclysm":
                for j in range(3):
                    r=(10+20*j+15*u)*self.scale
                    stamp(d,o,r,rgba(c,85+80*u),3)
            else:
                r={"rupture":4,"collapse":5,"claw":3,"summon":5}.get(k,4)*self.scale
                stamp(d,p,r,rgba(c,210),3);self.rune(d,p,r*.85,u,t,c)
            if self.inside(p):text(d,(p[0],p[1]-34),LABEL[k],18,c,"ms")
        if f["focus"]:
            p=self.point(f["focus"]);r=7*self.scale;stamp(d,p,r,rgba(COL["ritual"],235),4);self.rune(d,p,r*.82,1,t,COL["ritual"])
        # Actual release events, never triggered by a canceled windup.
        recent=self.release_ticks[bisect.bisect_left(self.release_ticks,t-20):bisect.bisect_right(self.release_ticks,t)]
        for i in recent:
            k,z=self.releases[i];age=(t-i)/20;c=COL[k];p=self.point(z["center"]);o=self.point(z["origin"]);a=1-age
            if k=="lance":
                line(d,o,p,rgba(c,170*a),max(2,int(28*a)));line(d,o,p,rgba((236,252,255),245*a),max(1,int(8*a)))
            elif k=="cataclysm":
                for j in range(3):stamp(d,o,(age*80-j*5+5)*self.scale if age*80-j*5+5>0 else 2,rgba(c,220*a),max(1,int(8*a)))
            else:
                radius={"ritual":7,"claw":3,"rupture":4,"collapse":5,"summon":5}.get(k,4)*self.scale
                if k=="ritual":
                    for anchor in anchors:line(d,anchor,p,rgba(c,210*a),max(1,int(6*a)))
                    line(d,(p[0],max(self.rect[1],p[1]-260*a)),p,rgba((239,221,255),230*a),max(1,int(18*a)))
                if k=="rupture":
                    for j in range(8):
                        angle=j*math.tau/8+i*.31
                        pts=[p]
                        for step in range(1,5):
                            dist=radius*step/4*(.35+.65*age)
                            ang=angle+(.18 if step%2 else -.16)
                            pts.append((p[0]+math.cos(ang)*dist,p[1]+math.sin(ang)*dist))
                        d.line(pts,fill=rgba(c,230*a),width=max(1,int(5*a)))
                elif k=="collapse":
                    circle(d,p,radius*(1-age)*.65,rgba((14,10,38),220*a))
                    for j in range(3):polygon(d,p,radius*(.25+j*.2)*(1-.5*age),6,t*.1+j,rgba(c,215*a),3)
                elif k=="summon":
                    for j in range(3):polygon(d,p,radius*(.4+j*.22),6,t*.06+j,rgba(c,190*a),3)
                elif k=="claw":
                    for j in range(3):
                        q=(p[0]+(j-1)*10,p[1])
                        d.arc((q[0]-radius,q[1]-radius,q[0]+radius,q[1]+radius),200,310,fill=rgba(c,235*a),width=max(1,int(9*a)))
                stamp(d,p,max(2,radius*age),rgba(c,230*a),max(1,int(12*a)))
                stamp(d,p,radius*(.35+.65*age),rgba(c,150*a),3)
                circle(d,p,max(2,18*a),rgba((255,242,226),200*a))
            rng=random.Random(i*137)
            for j in range(22 if k!="ritual" else 48):
                angle=rng.random()*math.tau;dist=(rng.random()*.8+.2)*(25+70*age)
                q=(p[0]+math.cos(angle)*dist,p[1]+math.sin(angle)*dist)
                if self.inside(q):circle(d,q,1.5+2*a,rgba(c,190*a))
        # Real corpses and role-specific silhouettes.
        for cid,q in f["corpses"].items():
            p=self.point(q)
            if self.inside(p):
                line(d,(p[0]-6,p[1]-6),(p[0]+6,p[1]+6),(155,125,128),2);line(d,(p[0]+6,p[1]-6),(p[0]-6,p[1]+6),(155,125,128),2)
        for cid,row in f["actors"].items():
            p=self.point(pos[cid])
            if not self.inside(p):continue
            role=self.h["roles"].get(cid,"beast");boss=cid=="beast1";hostile=cid not in self.h["roles"];c=(222,95,113) if hostile else (181,148,234) if row[6] else (108,189,225) if role=="vanguard" else (121,226,173) if role in ("priest","bishop") else (235,199,126)
            r=24 if boss else 9;circle(d,(p[0]+2,p[1]+4),r+3,(8,14,20,145));circle(d,p,r,c);stamp(d,p,r,(239,239,230),2)
            if boss:
                # Stylized dragon silhouette with wings; tactical marker not a game sprite.
                x,y=p
                d.polygon([(x-8,y-7),(x-40,y-22),(x-31,y+7),(x-12,y+15)],fill=(113,47,75));d.polygon([(x+8,y-7),(x+40,y-22),(x+31,y+7),(x+12,y+15)],fill=(113,47,75))
                polygon(d,p,28,6,t*.007,(255,154,165),2)
                text(d,(p[0],p[1]-39),"蝕界古龍",19,(255,196,195),"ms")
            elif role in ("priest","bishop"):
                line(d,(p[0]-5,p[1]),(p[0]+5,p[1]),(242,255,235),2);line(d,(p[0],p[1]-5),(p[0],p[1]+5),(242,255,235),2)
            elif role in ("archer","sniper"):
                d.arc((p[0]-6,p[1]-6,p[0]+6,p[1]+6),-90,90,fill=(255,244,206),width=2)
            elif row[6]:self.rune(d,p,13,1,t,(214,177,255))
            if row[7]:
                fx,fy=row[4:6];q=(p[0]+fx*11,p[1]+fy*11);line(d,(q[0]-fy*9,q[1]+fx*9),(q[0]+fy*9,q[1]-fx*9),(157,233,255),5)
                if "重盾" in f.get("flash",{}).get(cid,""):
                    stamp(d,q,20+4*math.sin(t),rgba(COL["shield"],225),4)
                    for j in range(6):
                        angle=j*math.tau/6+t*.05;line(d,q,(q[0]+math.cos(angle)*27,q[1]+math.sin(angle)*27),rgba(COL["shield"],150),2)
            if not boss:bar(d,p[0]-10,p[1]-15,20,3,row[2]/max(1,row[3]),(130,220,151))
        for _,x,y in f["projectiles"]:
            p=self.point((x,y))
            if self.inside(p):circle(d,p,3,(255,235,161));stamp(d,p,5,(255,217,124,120),1)
        for i,cid,q,delta in self.hp_events[bisect.bisect_left(self.hp_ticks,t-9):bisect.bisect_right(self.hp_ticks,t)]:
            p=self.point(q);age=(t-i)/9
            if self.inside(p):
                if delta>0:
                    stamp(d,p,10+age*19,rgba(COL["heal"],200*(1-age)),3)
                    for j in range(3):circle(d,(p[0]+math.sin(j*2+age*2)*11,p[1]-age*26+j*3),2,rgba(COL["heal"],210*(1-age)))
                text(d,(p[0],p[1]-22-24*age),f"{delta:+.0f}",24 if cid=="beast1" else 16,(129,250,169) if delta>0 else (255,218,164),"ms")
        # Mask any outside tactical field effects; UI remains crisp and stable.
        im.paste(self.base.crop((0,0,W,self.rect[1])),(0,0));im.paste(self.base.crop((0,self.rect[3]+1,W,H)),(0,self.rect[3]+1));im.paste(self.base.crop((0,self.rect[1],self.rect[0],self.rect[3]+1)),(0,self.rect[1]));im.paste(self.base.crop((self.rect[2]+1,self.rect[1],W,self.rect[3]+1)),(self.rect[2]+1,self.rect[1]))
        d=ImageDraw.Draw(im,"RGBA");x=1502
        text(d,(x,155),"戰況紀錄",28,(237,224,195));text(d,(x,200),clock(t),48,(239,246,250));text(d,(1856,218),f"{speed:g}×",24,(174,204,222),"ra")
        text(d,(x,280),f"古龍 HP   {f['boss_hp']:,} / {self.h['boss_max']:,}",24)
        bar(d,x,320,350,16,f["boss_hp"]/self.h["boss_max"],(221,96,125))
        text(d,(x,350),f"階段 {f['phase']}  ｜  生還 {f['alive']}/20",22)
        text(d,(x,400),"核心鍊成",23,(208,174,255));bar(d,x,439,350,16,progress,(176,132,242))
        text(d,(x,468),f"{progress*100:05.1f}%  ｜  脈衝 {len(f['pulses'])}/3",22)
        text(d,(x,505),"暫停｜進度保留" if f["paused"] else "儀式進行中" if f["outcome"]=="ongoing" else "討伐結束",20,(231,182,116) if f["paused"] else (175,202,237))
        text(d,(x,555),f"全域天災 {f['events'].get('cataclysm_release',0)}/3",21,(255,130,155))
        text(d,(x,588),f"重盾承擊 {f['events'].get('shield_intercept',0)} 次",21,(145,222,249))
        text(d,(x,621),f"續唱 {f['events'].get('ritual_resumes',0)} 次",21,(209,170,249))
        text(d,(x,654),f"治療量 {f['events'].get('healed',0):,}",21,(150,235,179))
        text(d,(x,698),"世界總覽 2500 × 2000",19,(156,181,200))
        mx,my,mw,mh=x,734,350,220
        d.rectangle((mx,my,mx+mw,my+mh),fill=(27,48,51),outline=(87,116,127),width=2)
        for q in self.h["terrain"][::3]:circle(d,(mx+q[0]/2500*mw,my+q[1]/2000*mh),.8,(94,118,109))
        fx,fy,fw,fh=self.field;d.rectangle((mx+fx/2500*mw,my+fy/2000*mh,mx+(fx+fw)/2500*mw,my+(fy+fh)/2000*mh),outline=(244,204,135),width=2)
        for cid,q in pos.items():circle(d,(mx+q[0]/2500*mw,my+q[1]/2000*mh),2,(237,107,133) if cid not in self.h["roles"] else (159,211,234))
        text(d,(x,973),"紫：儀式  藍：重盾  綠：治療",17,(160,184,200))
        if recent:
            k,z=self.releases[recent[-1]];text(d,(self.rect[0]+18,self.rect[1]+20),LABEL[k],32,COL[k])
            if k=="ritual":text(d,(self.rect[0]+18,self.rect[1]+65),f"古龍承傷 {z['damage']:,}",28,(242,217,255))
        if t>=self.frames[-1]["tick"]-1 and f["outcome"]=="win":
            text(d,(self.rect[0]+30,self.rect[1]+120),"討伐成功",56,(248,223,164))
        text(d,(43,1041),"原始數據不變 ｜ 視覺位置插值、特效與音效為後期製作 ｜ 觀戰非遊戲實機畫質",19,(136,162,180))
        return im
def hcenter(h):return h["center"]
def soundtrack(path,segments,events,duration):
    sr=44100;n=int((duration+1)*sr);audio=np.zeros(n,dtype=np.float32)
    def outtime(t):
        for a,b,lo,hi,sp in segments:
            if lo<=t<=hi:return a+(t-lo)/10/sp
        return duration
    rng=np.random.default_rng(43)
    for t,k in events:
        start=int(outtime(t)*sr);length=int(sr*(1.4 if k in ("ritual","cataclysm") else .55));u=np.arange(length)/sr
        noise=rng.standard_normal(length);freq={"ritual":110,"cataclysm":37,"lance":390,"collapse":75,"rupture":55,"claw":85,"summon":68,"shield":650,"heal":520,"death":60}.get(k,100)
        envelope=np.minimum(1,u*100)*np.exp(-u*(3 if k in ("ritual","cataclysm") else 8))
        sig=(.55*np.sin(2*np.pi*(freq*u- min(freq*.2,10)*u*u))+.15*np.sin(2*np.pi*freq*2.01*u)+.1*noise)*envelope
        end=min(n,start+length);audio[start:end]+=sig[:end-start]*.45
    # Quiet original synthetic atmosphere; no borrowed score.
    u=np.arange(n)/sr;audio+=.025*np.sin(2*np.pi*55*u)*(.65+.35*np.sin(u*.7));audio+=.012*np.sin(2*np.pi*82.5*u)
    audio=np.tanh(audio)*.86
    with wave.open(str(path),"wb") as f:f.setparams((1,2,sr,0,"NONE","not compressed"));f.writeframes((audio*32767).astype("<i2").tobytes())
def render(source,out):
    h,frames,zones=load(source);segments,events,duration=timeline(frames,zones);scene=Scene(h,frames,zones);out.mkdir(parents=True,exist_ok=True)
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    soundtrack(out/"sound.wav",segments,events,duration)
    n=math.ceil((duration+1)*FPS)
    cmd=[ff,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(out/"sound.wav"),"-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart","-shortest",str(out/"cinematic.mp4")]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE);j=0
    try:
        for i in range(n):
            time=i/FPS
            while j<len(segments)-1 and time>=segments[j][1]:j+=1
            a,b,lo,hi,speed=segments[j];t=min(hi,lo+max(0,time-a)*10*speed)
            im=scene.frame(t,speed)
            if i==0:im.save(out/"poster.png")
            if i%600==0:print("CINEMATIC_RENDER",i,n,flush=True)
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError("encode failed")
    except BaseException:
        p.kill();p.wait();raise
    info={"width":W,"height":H,"fps":FPS,"frames":n,"duration":n/FPS,"simulation_seconds":frames[-1]["tick"]/10,"roster":h["roster"],"seed":h["seed"],"outcome":frames[-1]["outcome"],"boss_hp":frames[-1]["boss_hp"],"alive":frames[-1]["alive"],"timeline":segments,"events":events,"audio":"original synthesized event cues","method":"native offline tactical rendering, 10Hz source, position interpolation, adaptive speed"}
    (out/"film.json").write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print("CINEMATIC_DONE",json.dumps({k:v for k,v in info.items() if k not in ("timeline","events")}),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();render(a.source,a.out)
