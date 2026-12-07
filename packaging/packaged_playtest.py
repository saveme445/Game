"""Entrypoint for the installed, offline Godot combat laboratory."""
import argparse,os,sys,traceback
from pathlib import Path
from datetime import datetime
from launch_godot_lab import run

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--headless",action="store_true")
    p.add_argument("--data-dir",type=Path)
    a=p.parse_args()
    root=Path(__file__).resolve().parent.parent
    data=(a.data_dir or Path(os.environ["LOCALAPPDATA"])/"Clausus"/"CombatLab").resolve()
    data.mkdir(parents=True,exist_ok=True)
    logs=data/"Logs";logs.mkdir(exist_ok=True)
    launcher_log=logs/("launcher-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".log")
    with launcher_log.open("w",encoding="utf-8") as log:
        oldout,olderr=sys.stdout,sys.stderr
        sys.stdout=sys.stderr=log
        try:
            result=run(root/"Clausus.exe",logs,smoke=a.smoke,headless=a.headless,model="basic",exported=True)
        except Exception:
            traceback.print_exc();result=1
        finally:
            sys.stdout,sys.stderr=oldout,olderr
    if result and not a.smoke and sys.platform=="win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,"啟動失敗，請查看日誌：\n"+str(launcher_log),"CLAUSUS",0x10)
    return result
if __name__=="__main__":sys.exit(main())
