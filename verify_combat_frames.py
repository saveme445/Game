"""Pixel validation of actual captured viewport. Fail on blank/frozen arena."""
from pathlib import Path
from PIL import Image,ImageChops
import sys,json
def main(src,out):
    for mode in ("pvp","pve"):
        frames=sorted(src.glob(mode+"-*.png"))
        if len(frames)<5:raise ValueError("too few frames "+mode)
        # Interior playfield only, excluding UI, to detect real graphical change.
        def load(p):
            im=Image.open(p).convert("RGB");w,h=im.size
            return im.crop((int(w*.04),int(h*.14),int(w*.75),int(h*.82)))
        changed=0;best=None;maxdiff=0;prev=load(frames[0])
        for p in frames[1:]:
            cur=load(p);box=ImageChops.difference(prev,cur).getbbox()
            if box:
                n=sum(1 for r,g,b in ImageChops.difference(prev,cur).getdata() if max(r,g,b)>25)
                if n>80:changed+=1
                if n>maxdiff:maxdiff=n;best=p
            prev=cur
        if changed<5 or best is None:raise ValueError("frozen/empty playfield "+mode)
        Image.open(best).save(out/(mode+".png"))
        print("FRAME_EVIDENCE "+json.dumps({"mode":mode,"frames":len(frames),"changed_frames":changed,"peak_changed_pixels":maxdiff,"selected":best.name}),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
