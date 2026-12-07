"""Local capability checks. No cloud requests, machine IDs or credential reads."""
import ctypes
import json
import os
import platform
import shutil
import sys
import urllib.request
from pathlib import Path

GIB=1024**3
MODEL="qwen3:4b-instruct"

def memory():
    if sys.platform!="win32": return None,None
    class Status(ctypes.Structure):
        _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
    s=Status(); s.length=ctypes.sizeof(s)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)): return None,None
    return s.total,s.available

def disk_available(path):
    p=Path(path).resolve()
    while not p.exists() and p!=p.parent: p=p.parent
    return shutil.disk_usage(p).free

def data_dir():
    if sys.platform=="win32":
        return Path(os.environ.get("LOCALAPPDATA",str(Path.home()/"AppData"/"Local")))/"Clausus"/"data"
    return Path.home()/".clausus"

def collect(target=None):
    total,available=memory()
    return {"system":platform.system(),"arch":os.environ.get("PROCESSOR_ARCHITEW6432",platform.machine()).lower(),
            "build":sys.getwindowsversion().build if sys.platform=="win32" else 0,
            "cores":os.cpu_count() or 1,"total_ram":total,"available_ram":available,
            "free_disk":disk_available(target or data_dir())}

def assess(facts):
    errors=[]; warnings=[]
    if facts["system"]!="Windows" or facts["arch"] not in ("amd64","x86_64") or facts["build"]<10240:
        errors.append("僅支援 Windows 10/11 x64；其他架構未驗證。")
    if facts["free_disk"]<GIB: errors.append("安裝磁碟可用空間不足 1 GiB。")
    if facts["total_ram"] is not None and facts["total_ram"]<4*GIB: errors.append("總記憶體不足 4 GiB（暫定測試門檻）。")
    if facts["available_ram"] is not None and facts["available_ram"]<GIB: errors.append("可用記憶體不足 1 GiB，請先關閉其他程式。")
    if facts["available_ram"] is None or facts["available_ram"]<6*GIB:
        warnings.append("可用記憶體偏低或未知，建議基礎模式；不能據此判定 GPU 可用性。")
    return {"ok":not errors,"errors":errors,"warnings":warnings,
            "suggested_mode":"basic" if warnings else "model_optional","facts":facts}

def request_json(path,body=None,timeout=2):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    data=json.dumps(body).encode("utf-8") if body is not None else None
    req=urllib.request.Request("http://127.0.0.1:11434"+path,data=data,headers={"Content-Type":"application/json"})
    with opener.open(req,timeout=timeout) as response:
        return json.loads(response.read(1024*1024))

def installed_models(request=request_json):
    try:
        raw=request("/api/tags")
        return sorted({m["name"] for m in raw.get("models",[]) if isinstance(m,dict) and isinstance(m.get("name"),str) and m["name"] and ":" in m["name"]})
    except (OSError,ValueError,TypeError,AttributeError):
        return []

def probe_model(model,request=request_json):
    if model not in installed_models(request): raise ValueError("所選模型未在本機安裝或 Ollama 未啟動。")
    # Explicitly requested tiny real inference, same context size as the game.
    raw=request("/api/chat",{"model":model,"messages":[{"role":"user","content":"Reply OK."}],"stream":False,
        "options":{"num_ctx":4096,"num_predict":16},"keep_alive":0},timeout=45)
    if not isinstance(raw.get("message",{}).get("content"),str) or not raw["message"]["content"].strip():
        raise ValueError("模型未回傳有效文字。")
    return True
