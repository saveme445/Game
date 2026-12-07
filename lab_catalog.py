"""Read-only descriptions of actual laboratory mechanics, not grants to the story hero."""
from parallel_magic import SPELLS
SKILLS=[
{"name":"普通攻擊｜J","detail":"消耗 8／7／10 體力。三段連擊，前搖 0.4／0.3／0.5 秒；末段射程兩格。一般攻擊只保留最後 0.3 秒內的一個指令。"},
{"name":"蓄力重擊｜K","detail":"消耗 14 體力，前搖 0.8 秒，總動作 1.8 秒，前方兩格及近側格。出招期間可移動與轉向；淨旋轉每 90 度暫加 10% 傷害，最多 20%。Q/E 旋轉；方向鍵獨立面向，C 恢復自動面向。"},
{"name":"防禦｜L","detail":"消耗 2 體力，維持 0.8 秒；正面格擋減半傷害。背面命中不受保護。"},
{"name":"翻滾｜Space","detail":"消耗 4 體力，最多位移兩格；前 0.3 秒傷害免疫，總恢復 0.6 秒。障礙可阻擋。"},
{"name":"武器附魔｜1","detail":"消耗 8 魔力，詠唱 1.2 秒，10 秒內下一次命中傷害 ×1.35。可在專注足夠時與物理攻擊並行。"},
{"name":"防護屏障（護持）｜2","detail":"消耗 6 魔力，詠唱 0.8 秒；6 秒內下一次受傷減半。一次性護盾，非持續無敵。"},
{"name":"干擾魔法｜3","detail":"消耗 10 魔力，詠唱 1 秒，需要手部動作；若魔獸在五格內且準備攻擊，延後其出招 0.4 秒。"},
{"name":"迴旋破勢｜F","detail":"實驗戰技：體力至少 20、可行動且敵人距離三格內。開啟提示後 2 秒內依序 J、K、L。成功產生兩格環形攻擊（重擊基礎 ×1.5）；失敗或遭打斷硬直 1.2 秒。"},
{"name":"節奏爆發｜G","detail":"同樣發動條件及 20 體力。依畫面提示在三次節拍各 ±0.2 秒內按下 J、L、K。成功使出同一實驗範圍技；失敗硬直 1.2 秒。實驗數值。"}]
TALENTS=[{"name":"基本行動","detail":"移動優先；一般物理 1 通道＋魔法 1 通道，目前已實作。"},{"name":"魔法多通道才能（未解鎖）","detail":"設計中：同時詠唱 3–5 種魔法，仍需魔力、專注與施法條件。"},{"name":"物理多通道才能（未解鎖）","detail":"設計中：雙刀／暗器等 3–5 通道，仍受手部、武器與體力限制。與魔法多通道才能互斥。"}]
def catalog(w,cid):
    import storage
    objects=[{"name":o["label"],"detail":f"實體 ID：{o['id']}｜重量 {storage.weight(o):g}"+("｜上方有個記號："+o["mark"] if o.get("mark") else "")} for o in w.objects.values() if o["state"]=="carried" and o["owner"]==cid]
    c=w.characters[cid]
    return {"技能":SKILLS,"裝備":[{"name":"目前：無實體武器／防具","detail":"本版仍使用原型近身戰技傷害公式（力量、DEX、blade 熟練度）；沒有已裝備武器。裝備切換及武器獨立數值尚未完成。"}],"道具":objects or [{"name":"背包空","detail":"沒有隨身實體物品。"}],"天賦":TALENTS,"人物":[{"name":c.name,"detail":f"生命 {c.hp:g}｜體力 {c.stamina:g}/{c.max_stamina:g}｜魔力 {c.mana:g}/{c.attributes['MANA_CAP']:g}"},{"name":"能力值","detail":"、".join(f"{k} {v:g}" for k,v in c.attributes.items())},{"name":"技能熟練度","detail":"、".join(f"{k} {v:g}" for k,v in c.skills.items()) or "無"}]}
