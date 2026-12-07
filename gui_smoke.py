"""Full local UI smoke: actual Tk buttons and asynchronous mock-model request pipeline."""
import json
import queue
import time
import tempfile
import tkinter as tk
from unittest.mock import patch
from main import GameClient
from game import HOME,WILD
from walk_scene import FIELD_GATE
from client_support import Diagnostics

def button(win,text):
    for w in win.winfo_children():
        if isinstance(w,tk.Button) and text in w.cget("text"): return w
        found=button(w,text)
        if found is not None: return found
    return None

def pump(predicate,timeout=5):
    until=time.monotonic()+timeout
    while not predicate() and time.monotonic()<until:
        root.update()
        time.sleep(.02)
    assert predicate(),"Timed out"

class MockPlayer:
    def __init__(self,model): pass
    def complete(self,messages,schema,output_tokens):
        payload=json.loads(messages[-1]["content"])
        assert payload["message"]=="你好，你是誰？"
        return '{"speak":true,"text":"你好，我是 Daren。"}'

root=tk.Tk()
errors=[]
def report(*args):
    import traceback
    errors.append(args)
    traceback.print_exception(*args)
try:
    with tempfile.TemporaryDirectory() as tmp,patch("main.Diagnostics",lambda:Diagnostics(tmp)),patch("main.OllamaPlayer",MockPlayer):
        client=GameClient(root,autostart=False,economy=False)
        root.report_callback_exception=report
        root.update()
        button(client.screen,"開始新人生").invoke()
        root.update()
        assert not errors,errors
        assert client.hero.location==HOME and not client.running
        assert "認識村民" in client.guide.cget("text")
        client.toggle_guide(); assert client.guide.cget("text")==""
        client.toggle_guide()
        client.rest_or_wake(); assert client.world.current_activity(client.actor)=="relax"
        assert "結束休息" in client.rest_button.cget("text")
        client.rest_or_wake(); assert client.world.current_activity(client.actor)=="awake"
        assert "成熟農田" in client.farm_label.cget("text")
        assert "第 1 天" in client.time_label.cget("text")
        assert client.time_label.winfo_ismapped()
        client.clock_speed.set(3)
        client.refresh()
        assert "×3" in client.clock_hint.cget("text")
        client.clock_speed.set(1)
        previous=client.world.minute
        client.world.minute=23*60
        client.refresh()
        assert "夜晚" in client.time_label.cget("text")
        client.world.minute=previous
        client.refresh()
        # Inspect a mature field using E flow, not a direct engine harvest.
        oid=next(o["id"] for o in client.world.objects.values() if o["kind"]=="farm_plot" and o["ready_minute"]<=client.world.minute)
        client.position=client.scene()["objects"][oid]
        client.selected=oid
        old=client.hero.inventory["food"]
        client.interact()
        root.update()
        assert client.hero.inventory["food"]==old
        assert client.crop_window.winfo_exists()
        button(client.crop_window,"採收").invoke()
        root.update()
        assert client.hero.inventory["food"]==old+4
        assert "食物 +4" in client.toast.cget("text")
        assert button(client.crop_window,"採收").cget("state")=="disabled"
        button(client.crop_window,"返回").invoke()
        # Chinese text through real Entry widget and Send button; notification must not steal focus.
        p=client.scene()["people"]["d"]
        client.position=(p[0],p[1]+1)
        incoming=client.session.act("d",{"action":"talk","target":"a","text":"你今天還好嗎？"},"ai")
        client.record_event(incoming)
        client.open_dialogue("d")
        root.update()
        conv=client.conversation
        assert "你今天還好嗎？" in conv["box"].get("1.0","end")
        assert isinstance(conv["window"],tk.Frame)
        assert not any(isinstance(x,tk.Toplevel) for x in root.winfo_children())
        assert conv["entry"].winfo_ismapped() and conv["entry"].winfo_height()>10
        conv["entry"].focus_force()
        root.update()
        assert root.focus_get()==conv["entry"]
        conv["entry"].insert(0,"你好，你是誰？")
        client.notice("測試通知")
        assert conv["entry"].get()=="你好，你是誰？"
        button(conv["window"],"送出訊息").invoke()
        pump(lambda: "你好，我是 Daren。" in conv["box"].get("1.0","end"))
        assert not conv["waiting"]
        assert "talk" in client.quest_done
        assert any(e["actor"]=="d" and e["action"].get("target")=="a" for e in client.session.events)
        client.finish_dialogue(conv,None)
        assert "……。" in conv["box"].get("1.0","end")
        client.escape()
        assert client.overlay is None
        client.escape()
        assert client.overlay is not None
        client.escape()
        assert client.overlay is None
        client.show_chat(); root.update()
        assert "你今天還好嗎？" in client.chat_box.get("1.0","end")
        assert "你好，我是 Daren。" in client.chat_box.get("1.0","end")
        client.close_panel()
        # Reproduce the user's blocked farm entrance with all four approaches occupied.
        client.running=True
        client.position=(15,16)
        client.npc_positions.update({cid:(HOME,pos) for cid,pos in
            {"b":(12,11),"c":(13,12),"e":(14,11),"f":(13,10),"d":(20,13)}.items()})
        act={"action":"farm","units":1}
        dec={"action":act,"focus":"food","intent":"farm","goal":"grow food","expected":"plant","important_memory":0}
        count=client.world.observe("d")["food_production"]["planted"]
        client.npc_plans["d"]={"action":act,"declaration":dec,"snapshot":client.world.dumps()}
        for i in range(80):
            client.advance_local(client.last_walk+.23)
            if "d" not in client.npc_plans: break
        assert client.world.observe("d")["food_production"]["planted"]==count+1
        client.npc_positions.clear()
        # NPC spatial decision visibly moves before performing a real scene transition.
        client.running=True
        client.position=(15,16)
        client.npc_positions["b"]=(HOME,(15,14))
        act={"action":"move","destination":WILD}
        dec={"action":act,"focus":"explore","intent":"walk","goal":"explore","expected":"arrive","important_memory":0}
        client.npc_plans["b"]={"action":act,"declaration":dec,"snapshot":client.world.dumps()}
        before=client.npc_positions["b"][1]
        for i in range(60):
            client.advance_local(client.last_walk+.23)
            if client.world.characters["b"].location==WILD: break
        assert client.world.characters["b"].location==WILD
        assert client.npc_positions["b"][1]!=before
        # Two real worker threads, blocked at a mock model barrier, not fake in-flight counts.
        import threading
        release=threading.Event()
        started=queue.Queue()
        def held_decision(player,obs,history):
            started.put(obs["self"]["id"])
            if not release.wait(5): raise RuntimeError("worker barrier timeout")
            return {"action":{"action":"wait"},"focus":"rest","intent":"wait","goal":"rest","expected":"time","important_memory":0}
        client.npc_plans.clear()
        client.actor_ready.clear()
        client.worker_limit.set(2)
        client.running=True
        with patch("main.decide_grounded",held_decision):
            try:
                client.request(); client.request(); client.request()
                assert len(client.inflight)==2
                ids={started.get(timeout=3),started.get(timeout=3)}
                assert len(ids)==2 and client.actor not in ids
                assert started.empty()
                client.running=False
            finally:
                release.set()
            pump(lambda:not client.inflight)
        client.running=False
        client.position=(FIELD_GATE[0],FIELD_GATE[1]+1)
        client.farm_panel()
        root.update()
        button(client.overlay,"空地").invoke()
        assert button(client.overlay,"開墾並種植").cget("state")=="normal"
        count=client.world.observe("a")["food_production"]["planted"]
        button(client.overlay,"開墾並種植").invoke()
        assert client.world.observe("a")["food_production"]["planted"]==count+1
        client.save_dir=__import__("pathlib").Path(tmp)
        client.save_game(); root.update()
        button(client.overlay,"存檔 1").invoke()
        assert (client.save_dir/"slot_1.save.json").exists()
        client.load_game(); root.update()
        assert button(client.overlay,"slot_1.save.json") is not None
        button(client.overlay,"slot_1.save.json").invoke(); root.update()
        assert "talk" in client.quest_done
        assert any(r["text"]=="你今天還好嗎？" for r in client.chat_log)
        client.report(); root.update()
        button(client.overlay,"匯出回報 ZIP").invoke()
        assert list(client.diagnostics.folder.glob("report_*.zip"))
        assert not any(isinstance(x,tk.Toplevel) for x in root.winfo_children())
        client.menu()
        root.update()
        assert client.session is None and not client.running
        client.settings()
        root.update()
        assert not errors,errors
        # Default player mode: new authoritative settlement, not the legacy fixture.
        client.economy=True
        client.new_game(); root.update()
        assert client.world.settlement is not None
        # A returned but invalidated decision must not consume an incoming event.
        w=client.world
        assert w.act("a",{"action":"talk","target":"b","text":"可以幫我嗎？"})["ok"]
        ids=[r["id"] for r in w.observe("b")["incoming_interactions"]["events"]]
        assert ids
        dec={"action":{"action":"wait"},"focus":"rest","intent":"wait","goal":"rest","expected":"time","important_memory":0}
        client.running=True
        client.reactions.add("b")
        with patch.object(client,"request"):
            client.inflight["b"]=client.generation
            client.pending.put((client.generation,client.session,"b",w.dumps(),None,dec,None,ids))
            client.poll_model()
            assert [r["id"] for r in w.observe("b")["incoming_interactions"]["events"]]==ids
            client.reactions.discard("b")
            client.inflight["b"]=client.generation
            client.pending.put((client.generation,client.session,"b",w.dumps(),None,dec,None,ids))
            client.poll_model()
            assert "b" in client.npc_plans
            assert [r["id"] for r in w.observe("b")["incoming_interactions"]["events"]]==ids
            client.advance_local(client.last_walk+.23)
            assert not w.observe("b")["incoming_interactions"]["events"]
        client.running=False
        client.actor_ready.clear()
        client.position=(FIELD_GATE[0],FIELD_GATE[1]+1)
        client.farm_panel(initial=(7,6)); root.update()
        assert button(client.overlay,"採收").cget("state")=="normal"
        old=client.hero.inventory["food"]
        button(client.overlay,"採收").invoke()
        assert client.hero.inventory["food"]==old+4
        assert client.world.settlement["accounts"]["a"]["tax"]==1
        assert button(client.overlay,"播種") is not None
        seed=client.world.settlement["accounts"]["a"]["seed"]
        button(client.overlay,"播種").invoke()
        assert client.world.settlement["accounts"]["a"]["seed"]==seed-1
        client.close_panel()
        client.farm_panel(initial=(7,7)); root.update()
        assert button(client.overlay,"他人所有").cget("state")=="disabled"
        client.close_panel()
        for kind,caption in (("market","買 種子"),("tax_office","繳納糧稅")):
            obj=next(o for o in client.world.objects.values() if o["kind"]==kind)
            x,y=obj["tile"]; client.position=(x,y+1)
            client.office_panel(obj["id"]); root.update()
            button(client.overlay,caption).invoke()
            client.close_panel()
        assert client.world.settlement["accounts"]["a"]["tax"]==0
        assert client.world.settlement["treasury"]==1
        p=client.scene()["people"]["d"]; client.position=(p[0],p[1]+1)
        client.person_panel("d"); root.update()
        button(client.overlay,"贈送物品").invoke(); root.update()
        food=client.hero.inventory["food"]; other=client.world.characters["d"].inventory["food"]
        button(client.overlay,"食物").invoke()
        assert client.hero.inventory["food"]==food-1
        assert client.world.characters["d"].inventory["food"]==other+1
        assert "贈送" in client.toast.cget("text")
        assert client.world.observe("d")["incoming_interactions"]["events"]
        client.person_panel("d"); root.update()
        button(client.overlay,"戰鬥").invoke(); root.update()
        hp=client.world.characters["d"].hp
        button(client.overlay,"攻擊").invoke()
        assert client.world.characters["d"].hp<hp
        assert any(e[1]=="d" and e[2].startswith("-") for e in client.effects)
        assert "d" in client.reactions
        assert button(client.overlay,"攻擊").cget("state")=="disabled"
        client.close_panel()
        client.menu(); root.update()
        assert not errors,errors
        print("SETTLEMENT_GUI_OK: own crop harvest, re-sow, foreign plot rejection, seed trade, tax payment, combat")
        client.new_serf_game(); root.update()
        m=client.world.settlement["manor"]
        assert m["announced"]
        assert any("勞役" in row["text"] for row in client.chat_log)
        client.person_panel(m["steward"]); root.update()
        button(client.overlay,"領地勞役與身分").invoke()
        root.update()
        assert button(client.overlay,"拒絕勞役").cget("state")=="normal"
        hp=client.hero.hp
        button(client.overlay,"拒絕勞役").invoke()
        client.run_estate(); root.update()
        assert client.hero.hp<hp and m["punished"]
        assert any(e["source"]=="system" and e["action"]["action"]=="manor_punish" for e in client.session.events)
        client.menu(); root.update()
        assert not errors,errors
        print("MANOR_GUI_OK: opening order, refusal, actual punishment and visible health")
        client.new_alpha_game(); root.update()
        assert button(client.overlay,"開始我的人生") is not None
        button(client.overlay,"開始我的人生").invoke()
        assert "黎明之前" in client.guide.cget("text")
        import night_world,hunt
        assert night_world.state(client.world) and hunt.state(client.world)["phase"]=="announced"
        import opportunities as opp
        p=opp.state(client.world)
        client.position=(15,16)
        client.parcel_panel(p["board_id"]); root.update()
        assert button(client.overlay,"返回") is not None
        client.close_panel()
        client.hero.location=WILD
        client.position=(5,14)
        client.parcel_panel(p["object_id"]); root.update()
        button(client.overlay,"帶走糧袋").invoke()
        assert p["carrier"]==client.actor
        food=client.hero.inventory["food"]
        client.show_bag(); root.update()
        button(client.overlay,"查看持有的糧袋").invoke(); root.update()
        button(client.overlay,"打開糧袋").invoke()
        assert client.hero.inventory["food"]==food+3
        assert p["status"]=="kept"
        client.menu(); root.update()
        assert not errors,errors
        print("ALPHA_STORY_GUI_OK: birth introduction and optional story guide")
        print("GUI_SMOKE_OK: menu, crop preview/harvest, Chinese dialogue and chat restore, rest cancellation, tutorial, two worker requests, farm board, Esc overlay, crowded farm path, NPC path, menu return")
finally:
    root.destroy()
