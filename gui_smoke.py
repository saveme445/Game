"""Headless display smoke test; run using xvfb-run on Linux."""
import tkinter as tk
from main import GameClient
from game import HOME
from walk_scene import FIELD_GATE

root=tk.Tk()
errors=[]
def report(*args): errors.append(args)
root.report_callback_exception=report
try:
    client=GameClient(root,autostart=False)
    root.update()
    client.new_game()
    root.update()
    assert client.hero.location==HOME
    assert not client.running
    assert "成熟農田" in client.farm_label.cget("text")
    client.position=(FIELD_GATE[0],FIELD_GATE[1]+1)
    client.draw()
    assert "農田" in client.hint.cget("text")
    e=client.act({"action":"harvest","units":1})
    assert e["ok"] and "食物 +4" in client.toast.cget("text")
    assert client.hero.inventory["food"]==5
    client.farm_panel()
    root.update()
    client.menu()
    root.update()
    assert client.session is None and not client.running
    client.settings()
    root.update()
    assert not errors,errors
    print("GUI_SMOKE_OK")
finally:
    root.destroy()
