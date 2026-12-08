"""CLAUSUS promotional film. Recorded events determine all shot timing and damage.
A separate offline compositor: light, lens, silhouettes, camera and sound are editorial.
No gameplay changes, no synthetic combat outcomes."""
import argparse,bisect,json,math,random,subprocess,wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageEnhance
from cinematic_capture import load
from cinematic_render import Scene,sample,text,stamp,circle,line,polygon,rgba,clamp,COL,LABEL,clock,font
W,H,FPS=1920,1080,60
GOLD=(242,213,151)
TITLES={"ritual":"十二人，共同改寫戰局。","cataclysm":"當天空開始崩塌。","rupture":"每一步，都可能是生死。","lance":"躲開。活下去。","collapse":"守住最後一道術式。","summon":"黑暗不只一種形態。","shield":"有人站在你的前方。","heal":"活著，才能繼續戰鬥。","death":"每一場勝利都有代價。","claw":"近身，是勇氣也是風險。"}
def plan(scene):
    f=scene.frames;end=f[-1]["tick"];selected=[]
    # Chronological highlights. Select one of each ordinary attack and every major event.
    seen=set()
    for tick,(k,z) in sorted(scene.releases.items()):
        if k in ("ritual","cataclysm") or k not in seen:
            selected.append((tick,k,z));seen.add(k)
    for tick,k in scene.special:
        if k not in seen:
            selected.append((tick,k,{}));seen.add(k)
    selected.sort()
    shots=[dict(kind="opening",lo=0,hi=min(32,end),speed=1.6,duration=3.6)]
    last=0
    for i,k,z in selected:
        if i-last<15 and k not in ("ritual","cataclysm"):continue
        before=38 if k=="ritual" else 42 if k=="cataclysm" else 14
        after=24 if k=="ritual" else 18
        lo=max(last,i-before);hi=min(end,i+after)
        if hi<=lo:continue
        speed=1.05 if k in ("ritual","cataclysm") else 1.6
        shots.append(dict(kind=k,lo=lo,hi=hi,speed=speed,duration=(hi-lo)/10/speed,event=i,center=z.get("center"),origin=z.get("origin")))
        last=hi
    shots.append(dict(kind="ending",lo=end,hi=end,speed=0,duration=5.5))
    elapsed=0
    for sh in shots:sh["start"]=elapsed;elapsed+=sh["duration"];sh["end"]=elapsed
    return shots,elapsed
def lightmask(size):
    y,x=np.ogrid[-1:1:complex(0,size[1]),-1:1:complex(0,size[0])]
    rr=x*x+y*y
    return Image.fromarray((np.clip((rr-.18)*.52,0,.78)*255).astype("uint8"),"L")
@lru_cache(None)
def vignette(size):return lightmask(size)
@lru_cache(None)
def dragon_sprite():
    # Hand-built dark fantasy overhead dragon silhouette. Decorative art only.
    im=Image.new("RGBA",(440,350));d=ImageDraw.Draw(im,"RGBA")
    cx,cy=220,170
    for side in (-1,1):
        def pts(seq):return [(cx+side*x,cy+y) for x,y in seq]
        membrane=[(12,-20),(65,-78),(135,-112),(192,-95),(158,-43),(180,-4),(127,-18),(116,36),(83,18),(61,52),(33,15)]
        d.polygon(pts(membrane),fill=(40,19,40,255),outline=(172,70,99,255),width=3)
        for j in range(1,9):
            u=j/9
            d.line(pts([(20,-9),(65+85*u,-68+34*u),(120+57*u,-95+90*u)]),fill=(78+int(25*u),32,56,230),width=4)
        for end in ((192,-95),(180,-4),(116,36),(61,52)):
            d.line(pts([(12,-15),(64,-62),end]),fill=(181,100,118,255),width=5)
        d.line(pts([(12,-20),(65,-78),(135,-112),(192,-95)]),fill=(245,153,151,230),width=3)
        d.polygon(pts([(20,24),(47,61),(56,48),(34,8)]),fill=(84,49,71),outline=(202,105,122),width=2)
        d.polygon(pts([(8,-52),(20,-85),(28,-105),(24,-68)]),fill=(215,166,136),outline=(254,215,175))
    d.polygon([(220,318),(206,271),(196,222),(198,177),(185,134),(194,100),(210,80),(230,80),(246,100),(255,134),(242,177),(244,222),(234,271)],fill=(65,34,55),outline=(205,102,123),width=3)
    for i in range(14):
        y=93+i*14;r=24*(1-i/17);d.polygon([(cx,y-9),(cx-r,y+7),(cx,y+16),(cx+r,y+7)],fill=(110-i*3,48-i,67-i),outline=(166-i*3,80-i,99-i))
    d.polygon([(193,93),(203,48),(220,33),(237,48),(247,93),(232,116),(208,116)],fill=(85,40,56),outline=(230,139,142),width=3)
    d.polygon([(207,75),(220,52),(233,75),(220,93)],fill=(157,68,85))
    d.line([(203,70),(213,77)],fill=(255,191,111),width=5);d.line([(237,70),(227,77)],fill=(255,191,111),width=5)
    d.line([(220,113),(220,284)],fill=(241,104,122,170),width=3)
    return im
@lru_cache(None)
def hero_sprite(role):
    colors={"vanguard":(120,197,225),"arcanist":(189,150,244),"priest":(116,221,171),"bishop":(116,221,171),"archer":(232,191,108)}
    c=colors.get(role,(220,179,130));im=Image.new("RGBA",(80,88));d=ImageDraw.Draw(im,"RGBA")
    d.ellipse((12,67,68,84),fill=(0,0,0,95))
    d.polygon([(40,19),(23,38),(13,75),(40,67),(67,75),(57,38)],fill=(25,29,44),outline=c,width=3)
    d.polygon([(40,22),(29,35),(25,63),(40,54),(55,63),(51,35)],fill=(*c,180))
    d.ellipse((29,8,51,30),fill=(211,184,151),outline=(255,223,187),width=2)
    if role=="vanguard":
        d.polygon([(8,24),(31,20),(36,53),(21,67),(8,49)],fill=(52,88,107),outline=(182,239,255),width=3)
        d.line((21,27,21,58),fill=(200,235,245),width=3);d.line((57,26,69,65),fill=(213,226,235),width=4)
    else:
        d.line((61,12,59,72),fill=(206,180,128),width=4);d.ellipse((54,5,68,19),fill=c,outline=(250,247,231),width=2)
    return im
def cover_crop(im,rect,focus,zoom):
    x0,y0,x1,y1=rect;w=x1-x0;h=y1-y0
    # fit 16:9 crop inside tactical area, never enlarge beyond available source.
    cw=min(w,h*16/9)/zoom;ch=cw*9/16
    x=clamp(focus[0]-cw/2,x0,x1-cw);y=clamp(focus[1]-ch/2,y0,y1-ch)
    return im.crop((round(x),round(y),round(x+cw),round(y+ch))).resize((W,H),Image.Resampling.BICUBIC)
def composite(scene,t,shot,at):
    f,pos=sample(scene.frames,t);k=shot["kind"];u=clamp(at/shot["duration"])
    raw=scene.frame(t,shot["speed"]);art=raw.convert("RGBA")
    # Read-only sprite overlays follow real actor position and facing.
    for cid,row in f["actors"].items():
        p=scene.point(pos[cid])
        if not scene.inside(p):continue
        if cid=="beast1":
            sprite=dragon_sprite().resize((116,92),Image.Resampling.LANCZOS)
            angle=math.degrees(math.atan2(row[5],row[4]))+90
            sprite=sprite.rotate(-angle,resample=Image.Resampling.BICUBIC,expand=True)
        else:sprite=hero_sprite(scene.h["roles"].get(cid,"beast")).resize((25,28),Image.Resampling.LANCZOS)
        art.alpha_composite(sprite,(round(p[0]-sprite.width/2),round(p[1]-sprite.height/2)))
    d=ImageDraw.Draw(art,"RGBA")
    # Layered additive energy ribbons, sparks and radial shock fronts sourced only from confirmed releases.
    recent=scene.release_ticks[bisect.bisect_left(scene.release_ticks,t-30):bisect.bisect_right(scene.release_ticks,t)]
    fx=Image.new("RGBA",art.size);fd=ImageDraw.Draw(fx)
    for i in recent:
        typ,z=scene.releases[i];p=scene.point(z["center"]);o=scene.point(z["origin"]);a=clamp(1-(t-i)/30);age=1-a;c=COL[typ]
        rng=random.Random(i*139)
        if typ=="ritual":
            for j,anchor in enumerate(scene.h["anchors"]):
                q=scene.point(anchor)
                pts=[]
                for n in range(17):
                    v=n/16;wave=math.sin(v*math.tau*2+t*.18+j)*9*math.sin(v*math.pi)
                    pts.append((q[0]+(p[0]-q[0])*v+wave,q[1]+(p[1]-q[1])*v-wave))
                fd.line(pts,fill=rgba(c,220*a),width=6)
                fd.line(pts,fill=rgba((255,244,255),230*a),width=2)
            for j in range(4):stamp(fd,p,max(5,(age*7+j*.55)*scene.scale),rgba(c,190*a),6-j)
            for j in range(5):
                x=p[0]+(j-2)*9;line(fd,(x,p[1]-130*a),(p[0],p[1]),rgba((255,234,255),220*a),3)
        elif typ=="cataclysm":
            for j in range(5):stamp(fd,o,max(5,(age*80-j*4)*scene.scale),rgba(c,160*a),max(2,12-j*2))
            for j in range(18):
                angle=j*math.tau/18;dist=scene.scale*(8+age*45);q=(o[0]+math.cos(angle)*dist,o[1]+math.sin(angle)*dist)
                line(fd,o,q,rgba(c,80*a),3)
        elif typ=="lance":
            line(fd,o,p,rgba(c,130*a),32);line(fd,o,p,rgba((229,252,255),240*a),8)
        else:
            for j in range(3):stamp(fd,p,(age*4+j*.7+1)*scene.scale,rgba(c,150*a),4)
        for j in range(95 if typ in ("ritual","cataclysm") else 35):
            ang=rng.random()*math.tau;v=rng.uniform(.2,1);r=(8+age*105)*v
            q=(p[0]+math.cos(ang)*r,p[1]+math.sin(ang)*r)
            if scene.inside(q):
                circle(fd,q,rng.uniform(1,3.4)*a+1,rgba(c,210*a))
                line(fd,q,(q[0]-math.cos(ang)*8*a,q[1]-math.sin(ang)*8*a),rgba(c,160*a),2)
    art=Image.alpha_composite(art,fx).convert("RGB")
    focus=scene.point(shot.get("center") or scene.h["center"])
    if k in ("cataclysm","ritual","opening","ending"):
        focus=scene.point(scene.h["center"]);zoom=1.03+.08*math.sin(u*math.pi)
    elif k in ("shield","heal"):
        focus=scene.point(scene.h["center"]);zoom=1.25+.15*math.sin(u*math.pi)
    else:zoom=1.45+.2*math.sin(u*math.pi)
    if k in ("opening","ending"):
        # Full overview rather than claiming a close shot is the entire battlefield.
        rect=scene.rect;field=art.crop(rect);field.thumbnail((W,H),Image.Resampling.LANCZOS);im=Image.new("RGB",(W,H),(8,11,20));im.paste(field,((W-field.width)//2,(H-field.height)//2))
    else:im=cover_crop(art,scene.rect,focus,zoom)
    # Soft bloom calculated on a reduced light layer, then graded and vignetted.
    small=im.resize((480,270),Image.Resampling.BILINEAR)
    bright=small.point(lambda x:max(0,min(255,(x-110)*2)))
    glow=bright.filter(ImageFilter.GaussianBlur(7)).resize((W,H),Image.Resampling.BILINEAR)
    im=ImageChops.screen(im,ImageEnhance.Brightness(glow).enhance(.48))
    im=ImageEnhance.Contrast(im).enhance(1.09)
    im=Image.composite(Image.new("RGB",(W,H),(5,8,17)),im,vignette((W,H)))
    d=ImageDraw.Draw(im,"RGBA")
    # Stable cinematic bars and a minimal authentic time/HP HUD.
    d.rectangle((0,0,W,90),fill=(4,7,12,245));d.rectangle((0,990,W,H),fill=(4,7,12,245))
    text(d,(48,21),"C L A U S U S",30,GOLD)
    text(d,(1872,25),f"{clock(t)}   ｜   {f['alive']}/20 生還",23,(212,223,234),"ra")
    text(d,(48,1013),"戰鬥精華・離線後期呈現",20,(164,177,193))
    text(d,(1872,1013),f"古龍  {f['boss_hp']:,} HP",23,(248,155,164),"ra")
    d.rounded_rectangle((730,33,1190,48),radius=7,fill=(55,28,42))
    if f["boss_hp"]>0:d.rounded_rectangle((730,33,730+460*f["boss_hp"]/scene.h["boss_max"],48),radius=7,fill=(231,83,124))
    if k=="opening":
        d.rectangle((0,90,W,990),fill=(5,7,15,145))
        text(d,(960,390),"C L A U S U S",90,GOLD,"mm")
        text(d,(960,520),"沒有人保證你能活到黎明。",42,(245,236,218),"mm")
        text(d,(960,600),"蝕界古龍・二十人討伐",26,(195,205,225),"mm")
    elif k=="ending":
        d.rectangle((0,90,W,990),fill=(5,7,15,164))
        text(d,(960,374),"討伐成功" if f["outcome"]=="win" else "戰鬥結束",68,GOLD,"mm")
        text(d,(960,483),"每一場勝利，都由選擇換來。",36,(245,233,218),"mm")
        text(d,(960,560),f"實際戰鬥 {clock(t)}   ｜   {f['alive']} 人生還",25,(198,211,228),"mm")
        text(d,(960,687),"CLAUSUS  ·  開發中",28,GOLD,"mm")
    elif u<.5:
        text(d,(48,117),LABEL.get(k,k),34,COL.get(k,GOLD))
        text(d,(48,161),TITLES.get(k,""),25,(235,232,225))
    # Soft shot transitions, not temporal fabrication.
    alpha=int(200*max(0,1-min(at,shot["duration"]-at)/.17))
    if alpha>0:
        d.rectangle((0,90,W,990),fill=(4,7,12,alpha))
    return im
def soundtrack(path,shots,duration):
    sr=44100;n=math.ceil(duration*sr);u=np.arange(n)/sr
    # Original dark fantasy score, generated from oscillators and transient synthesis.
    audio=np.zeros(n,dtype=np.float32);rng=np.random.default_rng(44)
    chords=[(55,82.41,110,130.81),(49,73.42,98,116.54),(65.41,98,130.81,155.56),(55,82.41,110,146.83)]
    for j in range(math.ceil(duration/4)):
        lo=int(j*4*sr);hi=min(n,lo+4*sr);x=np.arange(hi-lo)/sr;env=np.minimum(x*2,1)*np.minimum((4-x)*1.5,1)
        for freq in chords[j%4]:
            audio[lo:hi]+=.022*env*(np.sin(math.tau*freq*x)+.4*np.sin(math.tau*freq*2*x+.7*np.sin(x*2.4)))
    def cue(at,k,amp=1):
        lo=max(0,int(at*sr));length=min(n-lo,int(sr*(1.8 if k in ("ritual","cataclysm") else .65)))
        if length<=0:return
        x=np.arange(length)/sr;freq={"ritual":94,"cataclysm":36,"lance":410,"collapse":65,"shield":510,"heal":660,"rupture":50,"claw":90,"summon":72}.get(k,55)
        env=np.minimum(1,x*95)*np.exp(-x*(2.8 if k in ("ritual","cataclysm") else 7))
        noise=rng.standard_normal(length);sig=(.55*np.sin(math.tau*(freq*x-min(freq*.22,15)*x*x))+.16*np.sin(math.tau*freq*2.013*x)+.1*noise)*env
        audio[lo:lo+length]+=.32*amp*sig
    for at in np.arange(0,duration,.5):
        cue(at,"beat",.18 if int(at*2)%4 else .4)
    for sh in shots:
        if "event" in sh:cue(sh["start"]+(sh["event"]-sh["lo"])/10/sh["speed"],sh["kind"],1.3)
    fade=np.minimum(1,u*2)*np.minimum(1,(duration-u)*1.4);audio=np.tanh(audio*1.7)*fade*.86
    with wave.open(str(path),"wb") as f:f.setparams((1,2,sr,0,"NONE","not compressed"));f.writeframes((audio*32767).astype("<i2").tobytes())
def render(source,out):
    import imageio_ffmpeg
    h,frames,zones=load(source);scene=Scene(h,frames,zones);shots,duration=plan(scene);out.mkdir(parents=True,exist_ok=True)
    soundtrack(out/"score.wav",shots,duration)
    ff=imageio_ffmpeg.get_ffmpeg_exe();n=math.ceil(duration*FPS)
    cmd=[ff,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(out/"score.wav"),"-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",str(out/"trailer.mp4")]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE);j=0;poster=False
    try:
        for i in range(n):
            time=i/FPS
            while j<len(shots)-1 and time>=shots[j]["end"]:j+=1
            sh=shots[j];at=time-sh["start"];t=min(sh["hi"],sh["lo"]+at*10*sh["speed"])
            im=composite(scene,t,sh,at)
            if not poster and sh["kind"]=="ritual" and t>=sh["event"]+5:
                im.save(out/"poster.jpg",quality=94);poster=True
            if i%600==0:print("TRAILER_RENDER",i,n,flush=True)
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError("trailer encode failed")
    except BaseException:p.kill();p.wait();raise
    if not poster:composite(scene,frames[-1]["tick"],shots[-1],2).save(out/"poster.jpg",quality=94)
    info={"width":W,"height":H,"fps":FPS,"duration":n/FPS,"frames":n,"actual_seconds":frames[-1]["tick"]/10,"outcome":frames[-1]["outcome"],"alive":frames[-1]["alive"],"source_ticks":len(frames),"shots":shots,"editorial":"stylized offline art, highlights only, not live graphics"}
    (out/"trailer.json").write_text(json.dumps(info,ensure_ascii=False,indent=2));print("TRAILER_DONE",json.dumps({k:v for k,v in info.items() if k!="shots"}),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();render(a.source,a.out)
