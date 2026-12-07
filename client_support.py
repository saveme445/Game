"""Local-only diagnostics and Windows canvas input isolation."""
import json
import platform
import sys
import time
import traceback
import zipfile
from pathlib import Path
from datetime import datetime
from collections import deque

class Diagnostics:
    def __init__(self,folder="playtest_reports"):
        self.folder=Path(folder)
        self.folder.mkdir(parents=True,exist_ok=True)
        self.id=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.path=self.folder/(self.id+".jsonl")
        self.entries=deque(maxlen=1000)
        self.error=None
    def log(self,kind,**details):
        row={"time":datetime.now().isoformat(timespec="seconds"),"kind":kind,**details}
        self.entries.append(row)
        try:
            with self.path.open("a",encoding="utf-8") as f:
                f.write(json.dumps(row,ensure_ascii=False,default=str)+"\n")
        except OSError as exc:
            self.error=str(exc)
    def export(self,path,story="",state=None,description=""):
        with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("README.txt","Local playtest diagnostics. May contain your in-game dialogue and character state. Review before sharing. No credentials, OS username, or environment dump.\n")
            z.writestr("report.json",json.dumps({"version":"player-v0.3","platform":platform.system(),
                        "python":platform.python_version(),"description":description,
                        "state":state,"log_write_error":self.error},ensure_ascii=False,indent=2))
            if self.path.exists(): z.write(self.path,"events.jsonl")
            else: z.writestr("events.jsonl","\n".join(json.dumps(e,ensure_ascii=False,default=str) for e in self.entries))
            z.writestr("chronicle.md",story)

def bind_canvas_ime(canvas,log):
    """Windows IMM context only for map focus; text widgets retain native IME."""
    if sys.platform!="win32": return
    try:
        import ctypes
        from ctypes import wintypes
        associate=ctypes.WinDLL("imm32").ImmAssociateContext
        associate.argtypes=[wintypes.HWND,wintypes.HANDLE]
        associate.restype=wintypes.HANDLE
        state={"active":False,"old":None,"hwnd":None}
        def enter(event):
            if state["active"]: return
            state["hwnd"]=canvas.winfo_id()
            state["old"]=associate(state["hwnd"],None)
            state["active"]=True
        def leave(event):
            if state["active"]:
                associate(state["hwnd"],state["old"])
                state["active"]=False
        canvas.bind("<FocusIn>",enter,add="+")
        canvas.bind("<FocusOut>",leave,add="+")
        canvas.bind("<Destroy>",leave,add="+")
    except Exception as exc:
        log("ime_setup_error",error=str(exc))


class PhysicalKeys:
    """Poll physical virtual-key state on Windows only while map has foreground focus."""
    CODES={"w":0x57,"a":0x41,"s":0x53,"d":0x44,"up":0x26,"down":0x28,"left":0x25,"right":0x27,
           "e":0x45,"f":0x46,"r":0x52,"t":0x54,"b":0x42,"j":0x4A,"k":0x4B,"l":0x4C,"space":0x20,"tab":0x09,"shift":0x10}
    def __init__(self):
        self.available=False
        self.previous=set()
        if sys.platform=="win32":
            import ctypes
            from ctypes import wintypes
            u=ctypes.WinDLL("user32")
            self.get=u.GetAsyncKeyState
            self.get.argtypes=[ctypes.c_int]; self.get.restype=ctypes.c_short
            self.fg=u.GetForegroundWindow; self.fg.restype=wintypes.HWND
            self.ancestor=u.GetAncestor
            self.ancestor.argtypes=[wintypes.HWND,wintypes.UINT]; self.ancestor.restype=wintypes.HWND
            self.available=True
    def foreground(self,root):
        return self.available and self.fg()==self.ancestor(root.winfo_id(),2)
    def reset(self):
        # Consume held keys during dialogs so returning doesn't trigger a stale action.
        self.previous={k for k,v in self.CODES.items() if self.get(v)&0x8000} if self.available else set()
    def read(self):
        held={k for k,v in self.CODES.items() if self.get(v)&0x8000} if self.available else set()
        pressed=held-self.previous
        self.previous=held
        return held,pressed
