"""A short gameplay-first comparison, using actual Godot replay render frames.
No generated actors or faked results. Original layered stereo audio."""
from pathlib import Path
import math,json,subprocess,wave
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg
P=Path("evidence");W,H=1920,1080;FPS=30
F=Path("godot_client/fonts/NotoSansCJKtc-Regular.otf")
def font(n):return ImageFont.truetype(str(F),n)
def t(d,p,s,n,c,anchor=None):d.text(p,s,font=font(n),fill=c,anchor=anchor)
def frames(mode):
    f=sorted((P/mode).rglob("replay-*.png"))
    if not f:raise ValueError("missing actual Godot replay")
    return f
def make_audio(path,length):
    sr=44100;n=round(length*sr);a=np.zeros((n,2),np.float32);rng=np.random.default_rng(612)
    def add(at,x,pan=0):
        lo=int(at*sr);hi=min(n,lo+len(x))
        if hi<=lo:return
        a[lo:hi,0]+=x[:hi-lo]*math.sqrt((1-pan)/2);a[lo:hi,1]+=x[:hi-lo]*math.sqrt((1+pan)/2)
    def boom(at,amp=1,metal=False):
        x=np.arange(int(sr*1.35))/sr;noise=rng.standard_normal(len(x))
        # Transient + pitched body + stereo reflection/tail, individually shaped.
        thud=np.sin(2*np.pi*(70*x+35*(1-np.exp(-x*8))/8))*np.exp(-x*6)
        click=noise*np.exp(-x*85)*.15
        ring=sum(np.sin(2*np.pi*f*x)*np.exp(-x*(5+j))*.06 for j,f in enumerate((330,509,817,1277))) if metal else 0
        add(at,(thud*.29+click+ring)*amp,-.18)
        add(at+.08,(thud*.08+click*.3)*amp,.4)
    # Original rhythmic arrangement: ostinato, evolving minor harmonies, low drums.
    notes=[110,130.81,146.83,98,110,164.81,146.83,130.81]
    for i,at in enumerate(np.arange(0,length,.34)):
        x=np.arange(int(.30*sr))/sr;f=notes[i%len(notes)]
        sig=sum(np.sin(2*np.pi*f*h*x+.2*np.sin(x*7*h))/(h*h) for h in range(1,5))
        add(at,.045*sig*np.minimum(1,x*35)*np.exp(-x*8),(-1)**i*.3)
        if i%4==0:boom(at,.65)
    for at in (0,3.2,8,13,17.5,21):
        if at<length:boom(at,1.5,at==8)
    x=np.arange(n)/sr
    for k,f in enumerate((55,82.41,130.81)):
        a[:,k%2]+=.025*np.sin(2*np.pi*f*x+.6*np.sin(x*.8))*np.minimum(1,x/2)
    a=np.tanh(a*1.5)*.82*np.minimum(1,(length-x)*2)[:,None]
    with wave.open(str(path),"wb") as w:w.setparams((2,2,sr,0,"NONE","not compressed"));w.writeframes((a*32767).astype("<i2").tobytes())
def main():
    rows=json.loads((P/"comparison.json").read_text());g=frames("guard");b=frames("idle")
    # Chronological subsequences; actual outcome cards; no fictitious human recording.
    shots=[("guard",g[:min(50,len(g))],4.0,"你站在古龍與術士之間。"),
           ("idle",b[:min(100,len(b))],4.0,"不架盾：同樣的隊友，同樣的攻擊。"),
           ("guard",g[:min(100,len(g))],5.0,"架盾：你的站位，就是隊友的生機。"),
           ("guard",g[max(0,len(g)-65):],7.0,"十二道術式，真正命中。"),
           ("end",[g[-1]],4.0,"CLAUSUS｜守住十二道術式")]
    total=sum(q[2] for q in shots);make_audio(P/"score.wav",total)
    ff=imageio_ffmpeg.get_ffmpeg_exe();cmd=[ff,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(P/"score.wav"),"-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",str(P/"promo.mp4")]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for mode,seq,length,caption in shots:
            count=round(length*FPS);last=None;img=None
            for i in range(count):
                j=min(len(seq)-1,int(i/count*len(seq)))
                if j!=last:
                    img=Image.open(seq[j]).convert("RGB");img.thumbnail((W,950),Image.Resampling.LANCZOS);last=j
                im=Image.new("RGB",(W,H),(9,14,24));im.paste(img,((W-img.width)//2,65));d=ImageDraw.Draw(im,"RGBA")
                d.rectangle((0,0,W,65),fill=(8,12,21));t(d,(35,12),"CLAUSUS  ｜  實機挑戰・自動化操作示範",25,(228,215,189))
                d.rectangle((0,950,W,H),fill=(8,12,21));t(d,(W/2,990),caption,34,(248,231,196),"mm")
                if mode=="end":
                    d.rectangle((0,65,W,950),fill=(5,10,18,210));t(d,(W/2,335),"守住十二道術式",72,(244,213,151),"mm")
                    t(d,(W/2,460),f"架盾：掩護 {rows['guard']['manual_blocks']} 次　｜　無操作：{rows['idle']['manual_blocks']} 次",34,(232,239,245),"mm")
                    t(d,(W/2,540),f"實際儀式傷害 {rows['guard']['damage']:,}",36,(210,176,255),"mm")
                    t(d,(W/2,660),"開發中・挑戰候選版",28,(174,189,209),"mm")
                if mode=="guard" and length==7 and i==count//2:im.save(P/"poster.jpg",quality=92)
                p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError("encoding failed")
    except BaseException:p.kill();p.wait();raise
    print("GAMEPLAY_PROMO_OK",total)
if __name__=="__main__":main()
