"""Actual Tk startup and chapter UI integration gate, no external model."""
import tempfile
import time
import tkinter as tk
from unittest.mock import patch
from main import GameClient
from client_support import Diagnostics
from observer import starter_world
from game import HOME,WILD
from map_world import MapWorld
import hunt

def find_button(parent,caption):
    for child in parent.winfo_children():
        if isinstance(child,tk.Button) and caption in child.cget("text"):
            return child
        found=find_button(child,caption)
        if found is not None: return found
    return None

def main():
    root=tk.Tk()
    errors=[]
    try:
        with tempfile.TemporaryDirectory() as tmp, patch("main.Diagnostics",lambda:Diagnostics(tmp)), patch("main.starter_world",lambda *a,**kw:starter_world(42,*a,**kw)):
            client=GameClient(root,autostart=False)
            root.report_callback_exception=lambda *args:errors.append(args)
            root.update()
            assert client.session is None and client.hunt_event_cursor==0
            menu=find_button(client.screen,"第一章")
            assert menu is not None
            menu.invoke(); root.update()
            assert not errors,errors
            find_button(client.overlay,"開始我的人生").invoke()
            assert hunt.state(client.world)["phase"]=="announced"
            # Resident blocking all exits must not immobilize the player.
            client.position=(18,15)
            for cid,pos in {"b":(19,15),"c":(17,15),"d":(18,14),"e":(18,16)}.items():
                client.world.characters[cid].location=HOME
                client.npc_positions[cid]=(HOME,pos)
            client.move_player("right")
            assert client.position==(19,15)
            assert client.npc_positions["b"]==(HOME,(18,15))
            client.open_dialogue("b")
            assert client.reserved_actor()=="b"
            conv=client.conversation
            conv["entry"].insert(0,"我還在打字")
            client.npc_plans["b"]={"action":{"action":"move","destination":WILD}}
            client.running=True
            client.advance_local(max(client.last_clock,client.last_walk)+.24)
            assert client.world.characters["b"].location==HOME
            assert conv["entry"].get()=="我還在打字"
            client.running=False
            client.close_panel()
            assert client.reserved_actor() is None
            client.open_dialogue("b")
            assert client.conversation["entry"].get()=="我還在打字"
            client.close_panel()
            # Drive the actual client clock once at the opening.
            client.advance_local(client.last_clock+1)
            assert client.hunt_event_cursor==len(client.world.life_events)
            client.world.advance_time(1200-client.world.minute)
            client.position=(5,14)
            import spatial_combat as spatial
            client.scene()
            cs=spatial.state(client.world)
            cs["positions"][client.actor]=[5,14]
            cs["beast"]=[6,14]
            cs["ready"]["beast"]=100
            client.refresh(); root.update()
            assert client.hero.location==WILD
            assert client.hunt_bar.winfo_manager()
            assert "棘脊獵獸" in client.hunt_status.cget("text")
            assert client.hunt_buttons["hunt_strike"].cget("state")=="normal"
            client.toggle_combat_lock()
            assert cs["locks"][client.actor]
            from types import SimpleNamespace
            key=SimpleNamespace(keysym="j",state=0)
            client.key(key)
            assert client.actor in cs["pending"]
            client.key(key)  # held-key repeat must not create a second command
            assert spatial.queued(client.world,client.actor)==[]
            client.key_release(key);root.update()
            client.key(SimpleNamespace(keysym="k",state=0))
            assert [c["verb"] for c in spatial.queued(client.world,client.actor)]==["hunt_heavy"]
            client.clear_combat_keys()
            client.draw();before_terrain=client.canvas.find_withtag("terrain_cache")
            client.draw()
            assert before_terrain and before_terrain==client.canvas.find_withtag("terrain_cache")
            before=hunt.state(client.world)["beast_hp"]
            for _ in range(4):spatial.tick(client.world,client.actor)
            assert hunt.state(client.world)["beast_hp"]<before
            client.advance_local(client.last_clock+1)
            assert client.hunt_event_cursor==len(client.world.life_events)
            assert any("命中棘脊獵獸" in line for line in client.journal)
            # Reload an actual world save and ensure the cursor is tied to that world.
            raw=client.world.dumps()
            client.open_world(MapWorld.loads(raw))
            assert client.hunt_event_cursor==len(client.world.life_events)
            client.world.advance_time(1739-client.world.minute)
            client.advance_local(client.last_clock+1)
            assert hunt.state(client.world)["dawn_result"]=="survived"
            assert client.hero.hp>0
            assert "撐過黎明" in client.guide.cget("text")
            scene=client.scene()
            x,y=scene["doors"][HOME]
            client.position=(x,y-1)
            e=client.act({"action":"move","destination":HOME})
            assert e and e["ok"]
            assert client.actor in hunt.state(client.world)["returned"]
            assert client.hero.location==HOME
            client.menu(); root.update()
            assert not errors,errors
            print("DAWN_GUI_OK: startup, menu, chapter, strike, reload, dawn, return")
    finally:
        root.destroy()

if __name__=="__main__":
    main()
