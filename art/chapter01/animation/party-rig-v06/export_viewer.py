"""Export real computed motion tracks + source texture layers to a self-contained HTML lab."""
import base64,io,gzip,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
import motion6 as m
ROOT=Path(__file__).resolve().parent
PARTS=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'party-v03-clean'
def b64(b):return base64.b64encode(b).decode('ascii')
def png(a):
 a=a.copy();a[a[:,:,3]==0,:3]=0;buf=io.BytesIO();Image.fromarray(a).save(buf,format='PNG',optimize=True);return 'data:image/png;base64,'+b64(buf.getvalue())
actors=[];reports=[]
for i in range(6):
 a=m.Actor(PARTS,i);actions=['idle','walk','run','dodge','recoil','signature']+(['horizontal','overhead','rising','thrust'] if i in (0,4) else []);clips={}
 for action in actions:
  states,r=m.schedule(a,action);reports.append(r);print(r,flush=True)
  mesh=np.array([s[1]+m.OFF for s in states],np.float32);mat=np.array([[z[:2].reshape(-1) for z in s[0][1]] for s in states],np.float32);mat[:,:,2]+=m.OFF[0];mat[:,:,5]+=m.OFF[1]
  # Each shape has a stable point count, shape type, color and line width.
  first=states[0][0][2];meta=[dict(kind=k,n=len(pts),color=c,width=w) for k,pts,c,w in first];shapes=np.array([np.concatenate([q[1] for q in s[0][2]]) for s in states],np.float32)
  assert all([len(z[1]) for z in s[0][2]]==[x['n'] for x in meta] for s in states)
  def packed(x):return b64(gzip.compress(x.astype('<f4').tobytes(),compresslevel=6))
  clips[action]=dict(n=len(states),mesh=packed(mesh),mats=packed(mat),shapes=packed(shapes),meta=meta,report=r)
 actors.append(dict(id=m.IDS[i],textures=[png(a.body)]+[png(z) for pair in a.arms for z in pair],clips=clips))
data=dict(fps=60,limit=6,vertices=m.V.tolist(),tri=m.TRI.reshape(-1).tolist(),actors=actors)
report=dict(tracks=len(reports),total_frames=sum(r['frames'] for r in reports),max_displacement=max(r['max_move'] for r in reports),min_area_ratio=min(r['min_area_ratio'] for r in reports),max_leg_reach_error=max(r['max_leg_reach_error'] for r in reports),details=reports)
(ROOT/'library-report.json').write_text(json.dumps(report,indent=2))
(ROOT/'viewer-data.json').write_text(json.dumps(data,separators=(',',':')))
print('EXPORT_OK',json.dumps({k:v for k,v in report.items() if k!='details'}),flush=True)
