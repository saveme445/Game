"""Own and wait for both child processes; keep application logs under an explicit root."""
import argparse,json,subprocess,sys,time,os
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent
def run(godot,log_root,smoke=False,headless=False,model="basic",chapter_replay=False,exported=False,graphics=None,feedback=False,combat_demo=False,replay_file=None,replay_render=False):
    engine=Path(godot).resolve(strict=True)
    # Unique directory avoids stale readiness files and log overwrites.
    run_dir=Path(log_root).resolve()/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_dir.mkdir(parents=True)
    print("CLAUSUS_RUN_DIR",run_dir,flush=True)
    ready=run_dir/"ready.json"
    report_args=[]
    if feedback and not smoke and not chapter_replay:
        report_args=["--report-endpoint",str(feedback)]
    bridge=None;client=None
    try:
        with (run_dir/"bridge.log").open("w",encoding="utf-8") as output:
            bridge=subprocess.Popen([sys.executable,"-u",str(ROOT/"godot_bridge.py"),"--port","0","--ready-file",str(ready),"--save-dir",str(run_dir/"Saves" if smoke or chapter_replay else run_dir.parent.parent/"Saves"),"--model","basic" if smoke or chapter_replay else model]+(["--smoke-fixture"] if smoke else [])+(["--chapter-replay"] if chapter_replay else [])+report_args+(["--replay-file",str(Path(replay_file).resolve())] if replay_file else [])+(["--replay-render"] if replay_render else []),cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0) if exported else 0)
            deadline=time.monotonic()+15
            while not ready.is_file():
                if bridge.poll() is not None:raise RuntimeError(f"Python bridge exited {bridge.returncode}")
                if time.monotonic()>deadline:raise RuntimeError("Python bridge readiness timeout")
                time.sleep(.05)
            port=json.loads(ready.read_text(encoding="utf-8"))["port"]
            args=[str(engine)]+([] if exported else ["--path",str(ROOT/"godot_client")])+["--log-file",str(run_dir/"godot.log")]
            if headless:args+=["--headless"]
            fps=60
            if exported:
                graphics=graphics or {}
                fps=int(graphics.get("fps",60))
                args+=["--max-fps",str(fps)]
                if not headless:
                    args+=["--fullscreen"] if graphics.get("fullscreen") else ["--resolution",graphics.get("resolution","960x640")]
            if smoke or chapter_replay or combat_demo:args+=["--audio-driver","Dummy"]
            args+=["--",f"--port={port}",f"--settings={run_dir.parent/'skill_keys.cfg'}"]
            if exported:args+=[f"--fps={fps}"]
            if smoke:args+=["--smoke"]
            if chapter_replay:args+=["--chapter-replay",f"--capture-dir={run_dir}"]
            if combat_demo:args+=["--combat-demo",f"--capture-dir={run_dir}"]
            if replay_render:args+=["--replay-render",f"--capture-dir={run_dir}"]
            print(f"CLAUSUS_LAUNCH port={port}",flush=True)
            env=os.environ.copy()
            # This runtime uses no user:// saves. Explicit logs and local environment
            # directories keep project-owned files together; OS/driver caches may differ.
            for key,folder in (("APPDATA","appdata"),("LOCALAPPDATA","localappdata"),("XDG_DATA_HOME","data"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache")):
                target=run_dir.parent/"runtime"/folder;target.mkdir(parents=True,exist_ok=True);env[key]=str(target)
            client=subprocess.Popen(args,cwd=ROOT,env=env)
            # Unlike invoking a Windows GUI exe with &, Popen.wait owns its actual lifetime.
            result=client.wait(timeout=270 if chapter_replay or combat_demo or replay_render else 60 if smoke else None)
            if feedback and not smoke and not chapter_replay and bridge.poll() is None:
                try:bridge.wait(timeout=7)
                except subprocess.TimeoutExpired:pass
            if result:raise RuntimeError(f"Godot exited {result}")
            if smoke:
                log=run_dir/"godot.log"
                if not log.exists() or "GODOT_BRIDGE_OK" not in log.read_text(encoding="utf-8",errors="replace"):
                    raise RuntimeError("Missing Godot smoke completion marker")
                print("CLAUSUS_LAUNCHER_OK",flush=True)
            if chapter_replay:
                log=run_dir/"godot.log"
                if not log.exists() or "GODOT_CHAPTER_REPLAY_OK" not in log.read_text(encoding="utf-8",errors="replace"):raise RuntimeError("Missing chapter replay marker")
                if not headless and any(not (run_dir/(n+".png")).is_file() for n in ("village","hunt","night","dawn","returned")):raise RuntimeError("Missing rendered chapter captures")
            if combat_demo:
                if "GODOT_COMBAT_DEMO_OK" not in (run_dir/"godot.log").read_text(encoding="utf-8",errors="replace"):raise RuntimeError("Missing combat demo marker")
            if replay_render and "GODOT_REPLAY_RENDER_OK" not in (run_dir/"godot.log").read_text(encoding="utf-8",errors="replace"):raise RuntimeError("Missing replay render marker")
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
    p=argparse.ArgumentParser();p.add_argument("--godot",required=True);p.add_argument("--logs",required=True);p.add_argument("--smoke",action="store_true");p.add_argument("--headless",action="store_true");p.add_argument("--model",default="basic");p.add_argument("--chapter-replay",action="store_true");p.add_argument("--combat-demo",action="store_true");p.add_argument("--replay-file");p.add_argument("--replay-render",action="store_true");a=p.parse_args()
    sys.exit(run(a.godot,a.logs,a.smoke,a.headless,a.model,a.chapter_replay,combat_demo=a.combat_demo,replay_file=a.replay_file,replay_render=a.replay_render))
