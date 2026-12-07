"""Local developer session: scheduling, factual event history and story export."""
import random
from game import Character, World, HOME, WILD
from map_world import MapWorld, PLACES as MAP_PLACES
from thought_network import update_mind, remember
from behavior import evolve

PLACES = {**MAP_PLACES, HOME: "家門口"}
ITEM_NAMES = {"food":"食物","stone":"石頭","wood":"木材","ridgeback_scale":"棘脊獵獸鱗片","ridgeback_hide":"棘脊獵獸獸皮"}
SOURCES = {"human": "玩家", "ai": "AI", "replay": "AI重播", "test": "測試指令", "system":"領地制度"}


def starter_world(seed=None, mapped=False, survival=False):
    rng = random.Random(seed)
    profiles = [
        ("a", "Alden", {"exploration": 70, "walking": 30}, "Explore the wilderness"),
        ("b", "Beren", {"stone collecting": 80, "walking": 20}, "Build a stone collection"),
        ("c", "Celia", {"rest": 60, "walking": 40}, "Keep enough food and rest"),
        ("d", "Daren", {"collecting wood": 70, "wealth": 30}, "Build a stock of wood"),
        ("e", "Elina", {"helping others": 80, "walking": 20}, "Share supplies when possible"),
        ("f", "Felix", {"exploration": 80, "food gathering": 20}, "Explore and find food"),
    ]
    characters=[Character.create(cid, name, rng, interests=interests, goals=[goal])
                  for cid, name, interests, goal in profiles]
    world=MapWorld(characters,survival=survival) if mapped else World(characters)
    if mapped:
        for mind in world.minds.values():
            mind["past_orientation"]=rng.random()
            mind["promise_reliability"]=rng.random()
    return world


def clock(minute):
    return f"Day {minute//1440+1} {minute//60%24:02}:{minute%60:02}"


def event_sentence(event):
    a = event["action"]
    verb = a.get("action")
    item = event.get("object_label") or ITEM_NAMES.get(a.get("item"), str(a.get("item", "")))
    name = event["name"]
    if not event["ok"]:
        return f"{name} 的行動未成功（{event['message']}）。"
    if verb == "parcel_recover": return f"{name} 撿到了一袋有主人標記的糧食。"
    if verb == "parcel_return": return f"{name} 歸還糧袋，收到 {event.get('coins',0)} 枚錢幣。"
    if verb == "parcel_keep": return f"{name} 打開糧袋，取得 {event['produced']} 份糧食。"
    if verb == "parcel_drop": return f"{name} 放下糧袋。"
    if verb == "manor_demand": return f"{name} 宣告：「{a['text']}」"
    if verb == "manor_serve": return f"{name} 開始服勞役。"
    if verb == "manor_refuse": return f"{name} 拒絕勞役。"
    if verb == "manor_punish": return f"{name} 處罰 {event['target_name']}，造成 {event['damage']} 點傷害。"
    if verb == "attack": return f"{name} 攻擊 {event['target_name']}，造成 {event.get('damage',0)} 點傷害。"
    if verb == "guard": return f"{name} 採取防禦姿態。"
    if verb == "wake_other": return f"{name} 打斷 {event['target_name']} 的休息。"
    if verb == "sow": return f"{name} 播種了一塊農地。"
    if verb == "pay_tax": return f"{name} 繳納 {event.get('produced',0)} 份糧稅。"
    if verb in ("buy","sell"): return f"{name} 完成交易：{a.get('item','')}。"
    if verb == "farm": return f"{name} 開墾了 {event.get('units',1)} 單位農地。"
    if verb == "harvest": return f"{name} 收成了 {event.get('produced',4)} 份食物。"
    if verb == "seize_food":
        return f"{name} 與 {event['target_name']} 發生物資爭奪，" + ("取得一份食物。" if event["conflict"]["transferred"] else "未取得食物。")
    if verb == "propose": return f"{name} 提出新計畫：「{a['text']}」（尚未建成）"
    if verb == "promise":
        return f"{name} 對 {event['target_name']} 作出一日承諾：「{a['text']}」"
    if verb == "talk":
        return f"{name} 對 {event['target_name']} 說：「{a['text']}」"
    if verb == "move":
        return f"{name} 前往{PLACES.get(a.get('destination'), '目的地')}。"
    if verb == "gather":
        return f"{name} 採集了一份{item}。"
    if verb == "pick_up":
        return f"{name} 撿起了一份{item}。"
    if verb == "drop":
        return f"{name} 放下了一份{item}。"
    if verb == "give":
        return f"{name} 將一份{item}送給 {event['target_name']}。"
    if verb == "inspect":
        return f"{name} 查看了{item}。"
    if verb == "use":
        return f"{name} 使用{item}休息。"
    if verb == "eat":
        return f"{name} 吃了一份食物。"
    if verb == "sleep": return f"{name} 上床睡覺。"
    if verb == "wake": return f"{name} 結束休息。"
    if verb == "rest":
        return f"{name} 休息了一段時間。"
    if verb == "wait":
        return f"{name} 等待了一段時間。"
    return f"{name} 觀察了周圍。"


class ObserverSession:
    def __init__(self, world):
        self.world = world
        self.events = []
        self.cursor = 0
        self.history = {}

    def next_actor(self, human=None):
        ids = list(self.world.characters)
        for _ in ids:
            actor = ids[self.cursor % len(ids)]
            self.cursor = (self.cursor + 1) % len(ids)
            if actor != human and self.world.characters[actor].hp > 0:
                return actor
        return None

    def act(self, actor, action, source, declaration=None):
        if source not in SOURCES:
            raise ValueError("Unknown controller source")
        recalled=set()
        if declaration is not None:
            if source!="ai" or not hasattr(self.world,"minds") or declaration["action"]!=action:
                raise ValueError("Invalid AI declaration")
            recalled={m["id"] for m in self.world.observe(actor)["thought_context"]["recalled"]}
        c=self.world.characters[actor]
        before={"hunger":c.hunger,"food":c.inventory.get("food",0),"stamina":c.stamina}
        alive_before=[cid for cid,c in self.world.characters.items() if c.hp>0]
        result = self.world.act(actor, action)
        if hasattr(self.world,"minds"):
            evolve(self.world,actor,action,result,declaration,before)
        if declaration is not None:
            mind=self.world.minds[actor]
            update_mind(mind,declaration,recalled)
            if not result["ok"]:
                remember(mind,self.world.minute,action,result)
        event = {"minute": self.world.minute, "actor": actor,
                 "name": self.world.characters[actor].name, "source": source,
                 "action": dict(action), "ok": result["ok"], "message": result["message"],
                 "minutes": result["minutes"], "object_label": result.get("object_label",""),
                 "units":result.get("units",0),"produced":result.get("produced",0),"conflict":result.get("conflict"),
                 "target_name": self.world.characters[action["target"]].name
                 if isinstance(action.get("target"), str) and action["target"] in self.world.characters else ""}
        event["coins"]=result.get("coins",0)
        event["damage"]=result.get("damage",0)
        event["target_hp"]=result.get("target_hp")
        event["deaths"]=[self.world.characters[cid].name for cid in alive_before if self.world.characters[cid].hp<=0]
        if hasattr(self.world,"minds"):
            event["behavior"]={k:v for k,v in self.world.minds[actor].get("behavior",{}).items() if k!="recent_speech"}
        if declaration is not None:
            event["declared_thought"]={k:declaration[k] for k in ("focus","intent","goal","expected")}
        self.events.append(event)
        history = self.history.setdefault(actor, [])
        history.append({"action": dict(action), "ok": result["ok"], "message": result["message"], "object_label":result.get("object_label","")})
        del history[:-6]
        return event

    def story(self):
        lines = ["# World chronicle / 世界紀事", "", "依照實際引擎事件生成；標籤屬開發者測試資訊。", ""]
        for e in self.events:
            lines.append(f"- {clock(e['minute'])} [{SOURCES[e['source']]}] {event_sentence(e)}")
            for name in e.get("deaths",[]): lines.append(f"  - 世界事件：{name} 死亡。")
            if "declared_thought" in e:
                d=e["declared_thought"]
                lines.append(f"  - AI 宣告的思緒：{d['focus']}｜意圖：{d['intent']}｜目標：{d['goal']}｜預期：{d['expected']}")
        if getattr(self.world,"settlement",None) and self.world.settlement.get("manor"):
            lines += ["", "## 領地事件（含存檔歷史）", ""]
            for item in self.world.settlement["manor"]["history"]:
                lines.append(f"- {clock(item['minute'])} {item['text']}")
        lines += ["", "## 結束狀態", ""]
        for c in self.world.characters.values():
            inv = "、".join(f"{ITEM_NAMES[k]} ×{v}" for k,v in c.inventory.items() if v) or "空"
            lines.append(f"- {c.name}｜{PLACES[c.location]}｜生命 {c.hp:.1f}｜飢餓 {c.hunger:.1f}｜體力 {c.stamina:.1f}｜背包 {inv}")
        return "\n".join(lines) + "\n"
