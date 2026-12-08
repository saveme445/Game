"""Versioned render-state recording, not video or a re-simulation of AI.
Only laboratory snapshots; no chapter dialogue, saves, local paths, or account data.
Full keyframes every 30 ticks, delta frames between, gzip, seekable in memory.
"""
import gzip,json,hashlib
from pathlib import Path
from copy import deepcopy
from snapshot_delta import Stream,apply
MAX_FRAMES=12000
MAX_LINE=4_000_000
MAX_TOTAL=128_000_000
FIELDS=("tick","started","lobby","scenario","arena_size","actor","people","beast","beast_hp","beast_max","beast_name","beast_facing","beast_armor","beast_open","beast_flash","hp","max_hp","scout","blink_ready","mana","max_mana","stamina","max_stamina","stage","terrain","terrain_view","swing","target","locked","cast","cast_visual","visual_events","attack_preview","projectiles","support_zones","traps","drops","corpses","effects","physical_fields","typed_magic_fields","fusion_fields","queue","magic_queue","rotation","rotation_risk","observer","observer_note","observer_paused","observer_actions","observer_moves","observer_retreats","observer_casts","move_intent","monster_choice","build","duel","ammo","flow","special","commit_status","perspective","vision_range","vision_angle","vision_facing","shadow_active","pursuit","magic_note","note","range_v2","sniper","fog","visible_cells","terrain_fog","parallel_ticks","move_attack_ticks","combat_role","ai_settings","raid_ritual","survival","twenty","endurance","challenge","apex")
def project(v):
    if v.get("chapter") or v.get("lobby"):raise ValueError("only active laboratory battle")
    out={k:deepcopy(v[k]) for k in FIELDS if k in v}
    # Keep renderer metadata, discard internal control queues and accumulated action history.
    if isinstance(out.get("duel"),dict):
        out["duel"]={k:out["duel"][k] for k in ("builds","policies","notes","winner") if k in out["duel"]}
    if isinstance(out.get("build"),dict):
        out["build"]={k:out["build"][k] for k in ("kit","attributes","role") if k in out["build"]}
    return out
def encode(obj):return json.dumps(obj,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode("utf-8")+b"\n"
class Recorder:
    def __init__(self,path,engine,meta):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.tmp=self.path.with_suffix(self.path.suffix+".part")
        self.f=gzip.open(self.tmp,"wb");self.stream=Stream();self.n=0;self.digest=hashlib.sha256();self.closed=False
        self.f.write(encode({"schema":1,"format":"clausus-combat","engine":engine,"tick_hz":10,"meta":meta}))
    def add(self,v):
        if self.n>=MAX_FRAMES:raise ValueError("replay too long")
        line=encode(self.stream.encode(project(v)))
        if len(line)>MAX_LINE:raise ValueError("frame too large")
        self.f.write(line);self.digest.update(line);self.n+=1
    def close(self):
        if self.closed:return
        self.closed=True
        self.f.write(encode({"end":self.n,"sha256":self.digest.hexdigest()}));self.f.close();self.tmp.replace(self.path)
    def __enter__(self):return self
    def __exit__(self,typ,*args):
        if typ is None:self.close()
        else:self.f.close();self.tmp.unlink(missing_ok=True)
class Replay:
    def __init__(self,path):
        self.frames=[];self.keys=[];self.index=0;self.paused=False;self.speed=1
        digest=hashlib.sha256();previous=None;serial=0;total=0
        with gzip.open(path,"rb") as f:
            self.header=json.loads(f.readline(MAX_LINE+1))
            if self.header.get("schema")!=1 or self.header.get("format")!="clausus-combat" or self.header.get("tick_hz")!=10:raise ValueError("unsupported replay")
            while True:
                line=f.readline(MAX_LINE+1)
                if not line or len(line)>MAX_LINE:raise ValueError("missing end or oversized frame")
                total+=len(line)
                if total>MAX_TOTAL:raise ValueError("replay exceeds decompressed limit")
                frame=json.loads(line)
                if "end" in frame:
                    if frame["end"]!=len(self.frames) or frame["sha256"]!=digest.hexdigest() or f.read(1):raise ValueError("replay integrity")
                    break
                if len(self.frames)>=MAX_FRAMES:raise ValueError("too many frames")
                previous,serial=apply(previous,serial,frame)
                if frame["wire"]=="full":self.keys.append(len(self.frames))
                self.frames.append(frame);digest.update(line)
        if not self.frames:raise ValueError("empty replay")
        self.seek(0)
    def seek(self,index):
        self.index=max(0,min(len(self.frames)-1,int(index)))
        start=max(k for k in self.keys if k<=self.index)
        self.state=None;self.serial=0
        for i in range(start,self.index+1):self.state,self.serial=apply(self.state,self.serial,self.frames[i])
    def step(self):
        if self.paused:return
        if self.index+1>=len(self.frames):self.paused=True;return
        self.index+=1;self.state,self.serial=apply(self.state,self.serial,self.frames[self.index])
    def snapshot(self):
        return dict(self.state,replay_info={"index":self.index,"frames":len(self.frames),"paused":self.paused,"speed":self.speed,"engine":self.header["engine"]})
    def command(self,cmd):
        action=cmd.get("action")
        if action=="replay_pause":self.paused=not self.paused
        elif action=="replay_seek":self.seek(self.index+int(cmd.get("offset",0)))
        elif action=="replay_next":self.seek(self.index+1)
        elif action=="replay_speed" and cmd.get("speed") in (.5,1,2,4):self.speed=cmd["speed"]
        else:return False
        return True
