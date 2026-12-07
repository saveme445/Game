"""Packaged Windows entry point, preflight and opt-in model selection."""
import argparse
import json
import os
import queue
import sys
import tempfile
import threading
import traceback
from pathlib import Path
import windows_runtime as runtime

def write_report(path,data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")

def self_test(path):
    import tkinter as tk
    from main import GameClient
    import alpha_story
    root=None; previous=Path.cwd()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            os.environ["GAME_DISTRIBUTED"]="1"
            os.environ["GAME_MODEL"]="basic"
            root=tk.Tk(); root.withdraw()
            client=GameClient(root,autostart=False)
            errors=[]
            root.report_callback_exception=lambda *a:errors.append(str(a[1]))
            client.new_alpha_game(); root.update_idletasks()
            assert alpha_story.state(client.world) is not None
            assert client.world.settlement["manor"]["announced"]
            assert not errors,errors
            root.destroy(); root=None
            os.chdir(previous)
        write_report(path,{"ok":True,"tested":"bundled Tcl/Tk, imports, alpha world and opening panel"})
        return 0
    except Exception:
        if root is not None: root.destroy()
        os.chdir(previous)
        write_report(path,{"ok":False,"error":traceback.format_exc()})
        return 1

def launch():
    import tkinter as tk
    from tkinter import messagebox,ttk
    root=tk.Tk()
    root.title("CLAUSUS | Windows 封閉測試")
    root.geometry("600x430")
    root.configure(bg="#182b35")
    try: result=runtime.assess(runtime.collect())
    except Exception as exc:
        messagebox.showerror("啟動檢查失敗",str(exc)); root.destroy(); return 1
    if not result["ok"]:
        messagebox.showerror("目前無法啟動","\n".join(result["errors"])); root.destroy(); return 2
    f=result["facts"]
    available="未知" if f["available_ram"] is None else f"{f['available_ram']/runtime.GIB:.1f} GiB"
    models=runtime.installed_models()
    def label(text,size=11):
        tk.Label(root,text=text,bg="#182b35",fg="#eee6d6",font=("Microsoft JhengHei",size),wraplength=550,justify="left").pack(pady=6)
    label("克勞賽斯  ·  Windows 封閉測試",18)
    label(f"Windows build {f['build']}  |  CPU 邏輯核心 {f['cores']}  |  可用 RAM {available}")
    label("基礎模式不需 Ollama 或獨立顯示卡。人物採規則型行為，對話不由生成式 AI 產生。")
    for warning in result["warnings"]: label(warning,10)
    selection=tk.StringVar(value=runtime.MODEL if runtime.MODEL in models else models[0] if models else "")
    status=tk.Label(root,text="本機模型："+("已偵測，需先測試才能使用" if models else "未偵測到；可直接玩基礎模式"),bg="#182b35",fg="#e4c58b",wraplength=550)
    status.pack(pady=5)
    ttk.Combobox(root,textvariable=selection,values=models,state="readonly",width=35).pack(pady=5)
    chosen=[None]; testing=[False]; pending=queue.Queue()
    def choose(mode):
        chosen[0]=mode; root.destroy()
    tk.Button(root,text="直接進入基礎模式",command=lambda:choose("basic"),padx=12,pady=8).pack(pady=8)
    def run_probe():
        if testing[0]: return
        model=selection.get()
        testing[0]=True; model_button.config(state="disabled"); status.config(text="正在測試本機模型，仍可選基礎模式。")
        def work():
            try: runtime.probe_model(model); pending.put((True,model))
            except Exception as exc: pending.put((False,type(exc).__name__+": "+str(exc)))
        threading.Thread(target=work,daemon=True).start()
        def poll():
            try: ok,value=pending.get_nowait()
            except queue.Empty: root.after(150,poll); return
            testing[0]=False
            if ok: choose(value)
            else: status.config(text="模型測試未成功："+value[:180]+"；請選基礎模式。"); model_button.config(state="normal")
        root.after(150,poll)
    model_button=tk.Button(root,text="測試並啟用本機生成式 AI",command=run_probe,state="normal" if models else "disabled",padx=12,pady=8)
    model_button.pack(pady=4)
    root.mainloop()
    if chosen[0] is None: return 0
    folder=runtime.data_dir(); folder.mkdir(parents=True,exist_ok=True); os.chdir(folder)
    os.environ.update(GAME_DISTRIBUTED="1",GAME_MODEL=chosen[0])
    os.environ.setdefault("GAME_GPU_DUTY","0.65")
    from main import GameClient
    game=tk.Tk(); GameClient(game); game.mainloop()
    return 0

def main():
    p=argparse.ArgumentParser(); p.add_argument("--preflight"); p.add_argument("--target"); p.add_argument("--self-test"); a=p.parse_args()
    if a.preflight:
        try: report=runtime.assess(runtime.collect(a.target))
        except Exception as exc: report={"ok":False,"errors":[str(exc)]}
        write_report(a.preflight,report); return 0 if report["ok"] else 2
    if a.self_test: return self_test(Path(a.self_test).resolve())
    try: return launch()
    except Exception:
        try:
            d=runtime.data_dir(); d.mkdir(parents=True,exist_ok=True); (d/"startup_error.txt").write_text(traceback.format_exc(),encoding="utf-8")
            from tkinter import messagebox
            messagebox.showerror("啟動失敗","遊戲未啟動。錯誤紀錄已保存於 Clausus/data/startup_error.txt。")
        except Exception: pass
        return 1

if __name__=="__main__": sys.exit(main())
