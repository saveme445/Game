"""Entrypoint for the installed, offline Godot combat laboratory."""
import argparse,os,sys,traceback,json
from pathlib import Path
from datetime import datetime
from launch_godot_lab import run

def graphics_settings(data):
    defaults={"fps":60,"resolution":"960x640","fullscreen":False}
    try:raw=json.loads((data/"graphics.json").read_text(encoding="utf-8"))
    except (OSError,ValueError):return defaults
    if not isinstance(raw,dict):return defaults
    if type(raw.get("fps")) is int and raw["fps"] in (30,60,120):defaults["fps"]=raw["fps"]
    if raw.get("resolution") in ("960x640","1200x800","1440x960","1920x1080","2560x1440","2720x1530"):defaults["resolution"]=raw["resolution"]
    defaults["fullscreen"]=raw.get("fullscreen") is True
    return defaults
def configure(data):
    print("CLAUSUS display settings (no driver changes)")
    print("1 - Safe / low load: 960x640, 30 FPS")
    print("2 - Standard: 960x640, 60 FPS")
    print("3 - Large window: 1200x800, 60 FPS")
    print("4 - Large / high refresh: 1440x960, 120 FPS")
    options={"1":(30,"960x640"),"2":(60,"960x640"),"3":(60,"1200x800"),"4":(120,"1440x960")}
    print("5 - Desktop fullscreen / 60 FPS")
    print("6 - 1920x1080 window / 60 FPS")
    print("7 - 2560x1440 window / 60 FPS")
    print("8 - 2720x1530 window / 60 FPS")
    options.update({"5":(60,"1920x1080"),"6":(60,"1920x1080"),"7":(60,"2560x1440"),"8":(60,"2720x1530")})
    try:key=input("Choice [Enter to cancel]: ").strip()
    except EOFError:return 0
    if key not in options:return 0
    fps,res=options[key]
    (data/"graphics.json").write_text(json.dumps({"fps":fps,"resolution":res,"fullscreen":key=="5"}),encoding="utf-8")
    print("Saved to",data/"graphics.json")
    return 0
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--headless",action="store_true")
    p.add_argument("--data-dir",type=Path)
    p.add_argument("--configure",action="store_true")
    p.add_argument("--feedback",action="store_true")
    p.add_argument("--check-update",action="store_true")
    p.add_argument("--replay-file",type=Path)
    a=p.parse_args()
    root=Path(__file__).resolve().parent.parent
    default_data=root/"Data" if (root/"portable.flag").is_file() else Path(os.environ["LOCALAPPDATA"])/"Clausus"/"CombatLab"
    data=(a.data_dir or default_data).resolve()
    data.mkdir(parents=True,exist_ok=True)
    if a.configure:return configure(data)
    if a.check_update:
        from update_check import check,stage
        try:
            result=check(root)
            if result["same"]:print("The published version matches this installation.");return 0
            print("Versions differ. Download the published version only if you want it; it may be older than this build.")
            try:answer=input("Download and verify official package? [y/N] ").strip().lower()
            except EOFError:answer=""
            if answer=="y":
                path=stage(result["manifest"],"portable" if (root/"portable.flag").is_file() else "setup",data/"Updates")
                print("Verified package:",path);print("Close the game, back up saves and install manually. No files were replaced.")
            return 0
        except (OSError,ValueError) as exc:print("Update check/download failed. Visit https://saveme445.github.io/Game/playtest.html");return 1
    feedback=False
    if a.feedback:
        # Release configuration must name a real developer-controlled HTTPS endpoint.
        try:cfg=json.loads((root/"feedback-config.json").read_text(encoding="utf-8"));endpoint=cfg["endpoint"]
        except (OSError,ValueError,KeyError,TypeError):print("Feedback service is not configured. No data collected.");return 0
        from urllib.parse import urlsplit
        if not isinstance(endpoint,str) or urlsplit(endpoint).scheme!="https":print("Invalid feedback service.");return 0
        print("This session sends aggregate game/performance statistics to "+endpoint+" at exit. No local feedback file; no chat, saves or device IDs. Server receives ordinary network metadata. No retry if unavailable.")
        try:feedback=endpoint if input("Allow submission for this session? [y/N] ").strip().lower()=="y" else False
        except EOFError:pass
        if not feedback:return 0
    logs=data/"Logs";logs.mkdir(exist_ok=True)
    launcher_log=logs/("launcher-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".log")
    with launcher_log.open("w",encoding="utf-8") as log:
        oldout,olderr=sys.stdout,sys.stderr
        sys.stdout=sys.stderr=log
        try:
            result=run(root/"Clausus.exe",logs,smoke=a.smoke,headless=a.headless,model="basic",exported=True,graphics=graphics_settings(data),feedback=feedback,replay_file=a.replay_file)
        except Exception:
            traceback.print_exc();result=1
        finally:
            sys.stdout,sys.stderr=oldout,olderr
    if result and not a.smoke and sys.platform=="win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,"啟動失敗，請查看日誌：\n"+str(launcher_log),"CLAUSUS",0x10)
    return result
if __name__=="__main__":sys.exit(main())
