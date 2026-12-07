"""Own and wait for both child processes; keep application logs under an explicit root."""
import argparse,json,subprocess,sys,time,os
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent
def run(godot,log_root,smoke=False,headless=False,model="basic"):
    engine=Path(godot).resolve(strict=True)
    # Unique directory avoids stale readiness files and log overwrites.
    run_dir=Path(log_root).resolve()/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_dir.mkdir(parents=True)
    print("CLAUSUS_RUN_DIR",run_dir,flush=True)
    ready=run_dir/"ready.json"
    bridge=None;client=None
    try:
        with (run_dir/"bridge.log").open("w",encoding="utf-8") as output:
            bridge=subprocess.Popen([sys.executable,"-u",str(ROOT/"godot_bridge.py"),"--port","0","--ready-file",str(ready),"--save-dir",str(run_dir/"Saves" if smoke else run_dir.parent.parent/"Saves"),"--model","basic" if smoke else model]+(["--smoke-fixture"] if smoke else []),cwd=ROOT,stdout=output,stderr=subprocess.STDOUT)
            deadline=time.monotonic()+15
            while not ready.is_file():
                if bridge.poll() is not None:raise RuntimeError(f"Python bridge exited {bridge.returncode}")
                if time.monotonic()>deadline:raise RuntimeError("Python bridge readiness timeout")
                time.sleep(.05)
            port=json.loads(ready.read_text(encoding="utf-8"))["port"]
            args=[str(engine),"--path",str(ROOT/"godot_client"),"--log-file",str(run_dir/"godot.log")]
            if headless:args+=["--headless"]
            if smoke:args+=["--audio-driver","Dummy"]
            args+=["--",f"--port={port}",f"--settings={run_dir.parent/'skill_keys.cfg'}"]
            if smoke:args+=["--smoke"]
            print(f"CLAUSUS_LAUNCH port={port}",flush=True)
            env=os.environ.copy()
            # This runtime uses no user:// saves. Explicit logs and local environment
            # directories keep project-owned files together; OS/driver caches may differ.
            for key,folder in (("APPDATA","appdata"),("LOCALAPPDATA","localappdata"),("XDG_DATA_HOME","data"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache")):
                target=run_dir.parent/"runtime"/folder;target.mkdir(parents=True,exist_ok=True);env[key]=str(target)
            client=subprocess.Popen(args,cwd=ROOT,env=env)
            # Unlike invoking a Windows GUI exe with &, Popen.wait owns its actual lifetime.
            result=client.wait(timeout=45 if smoke else None)
            if result:raise RuntimeError(f"Godot exited {result}")
            if smoke:
                log=run_dir/"godot.log"
                if not log.exists() or "GODOT_BRIDGE_OK" not in log.read_text(encoding="utf-8",errors="replace"):
                    raise RuntimeError("Missing Godot smoke completion marker")
                print("CLAUSUS_LAUNCHER_OK",flush=True)
            return 0
    except (RuntimeError,OSError,ValueError,subprocess.TimeoutExpired) as exc:
        print(f"CLAUSUS_START_FAILED: {exc}; logs: {run_dir}",file=sys.stderr,flush=True)
        return 1
    finally:
        for proc in (client,bridge):
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--godot",required=True);p.add_argument("--logs",required=True);p.add_argument("--smoke",action="store_true");p.add_argument("--headless",action="store_true");p.add_argument("--model",default="basic");a=p.parse_args()
    sys.exit(run(a.godot,a.logs,a.smoke,a.headless,a.model))
