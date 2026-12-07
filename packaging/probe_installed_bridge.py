"""Independent wire-level test using the actual installed embedded runtime."""
import json,socket,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
target=Path(sys.argv[1]).resolve()
target.mkdir(parents=True,exist_ok=True)
ready=target/"probe-ready.json"
with (target/"probe-bridge.log").open("w",encoding="utf-8") as log:
    p=subprocess.Popen([sys.executable,"-u",str(root/"godot_bridge.py"),"--port","0","--ready-file",str(ready),"--save-dir",str(target/"Saves")],cwd=root,stdout=log,stderr=subprocess.STDOUT)
    try:
        deadline=time.monotonic()+15
        while not ready.is_file():
            if p.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Installed bridge startup failed")
            time.sleep(.05)
        port=json.loads(ready.read_text())["port"]
        with socket.create_connection(("127.0.0.1",port),timeout=10) as s:
            with s.makefile("rb") as r:
                v=json.loads(r.readline())
                assert v["lobby"] and v["actor"]=="a"
                s.sendall(b'{"action":"enter","scenario":"observe"}\n')
                for _ in range(50):
                    v=json.loads(r.readline())
                    if v.get("observer")=="mixed" and v.get("cast_visual"):break
                else:raise RuntimeError("Installed bridge observer/cast did not appear")
                assert v["cast_visual"]["rings"]
        print("CLAUSUS_INSTALLED_WIRE_OK")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=10)
