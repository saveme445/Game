"""Read-only descriptions of actual laboratory mechanics, not grants to the story hero."""
from parallel_magic import SPELLS
from magic_physics import PRIMITIVES
from magic_composition import NEW
SKILLS=[
{"name":"普通攻擊｜J","detail":"實驗場普攻零體力。三段連擊，前搖 0.4／0.3／0.5 秒；末段射程兩格。一般攻擊只保留最後 0.3 秒內的一個指令。"},
{"name":"蓄力重擊｜K","detail":"實驗場重擊基礎成本約原值45%；前搖 0.8 秒，總動作 1.8 秒，前方兩格及近側格。出招期間可移動與轉向；只有本次重擊準備期間的同向旋轉每 90 度暫加 10% 命中傷害、6% 受傷，消耗 2 體力；至少間隔 0.2 秒，無角度上限。持續旋轉延後出招，停止後完成本次重擊；空轉不儲存傷害，下一招重新計算。Q/E 旋轉；方向鍵獨立面向，C 恢復自動面向。"},
{"name":"防禦｜L","detail":"消耗 2 體力，維持 0.8 秒；正面格擋減半傷害。背面命中不受保護。"},
{"name":"翻滾｜Space","detail":"消耗 4 體力，最多位移兩格；前 0.3 秒傷害免疫，總恢復 0.6 秒。障礙可阻擋。"},
{"name":"武器附魔｜1","detail":"消耗 8 魔力，詠唱 1.2 秒，10 秒內下一次命中傷害 ×1.35。可在專注足夠時與物理攻擊並行。"},
{"name":"防護屏障｜2","detail":"消耗 6 魔力，詠唱 0.8 秒；6 秒內下一次受傷減半。一次性護盾，非持續無敵。"},
{"name":"干擾魔法｜3","detail":"消耗 10 魔力，詠唱 1 秒，需要手部動作；若魔獸在五格內且準備攻擊，延後其出招 0.4 秒。"},
{"name":"迴旋破勢｜F","detail":"實驗戰技：體力至少 20、可行動且敵人距離三格內。開啟提示後 2 秒內依序 J、K、L（特殊提示鍵，不受一般快捷鍵配置影響）。成功產生兩格環形攻擊（重擊基礎 ×1.5）；失敗或遭打斷硬直 1.2 秒。"},
{"name":"節奏爆發｜G","detail":"同樣發動條件及 20 體力。依畫面提示在三次節拍各 ±0.2 秒內按下 J、L、K。成功使出同一實驗範圍技；失敗硬直 1.2 秒。實驗數值。"}]
SKILL_IDS=["hunt_strike","hunt_heavy","guard","hunt_evade","enchant","ward","disrupt","sequence","rhythm"]
for item,key in zip(SKILLS,SKILL_IDS):
    item["id"]=key;item["type"]="主動"
    item["name"]=item["name"].split("｜")[0]
SKILLS.extend([
{"id":"quick_cut","type":"主動","name":"迅擊","detail":"實驗場零體力；前搖 0.2 秒，總 0.7 秒；近身低傷害快速打擊。"},
{"id":"thrust","type":"主動","name":"突刺","detail":"實驗場零體力；前搖 0.5 秒，總 1.2 秒；基礎直線 2 格，傷害 ×1.1。"},
{"id":"sweep","type":"主動","name":"橫掃","detail":"實驗場零體力；前搖 0.6 秒，總 1.5 秒；近側格範圍攻擊，傷害 ×0.9。"},
{"id":"ember","type":"主動","name":"火矢","detail":"9 魔力；0.9 秒詠唱，手部動作，面向直線 5 格首個目標；完整七術式形成火矢；缺失節點可重構成熱場或短程熱束，依可用術式計算射程、能量與密度。"},
{"id":"frost","type":"主動","name":"霜縛","detail":"11 魔力；1.1 秒詠唱，手部動作，直線 4 格；基礎傷害 5，命中後延後移動最多 1.4 秒。"},
{"id":"mend","type":"主動","name":"微光治癒","detail":"12 魔力；1.4 秒詠唱，自己恢復 10 生命，不可復活。"},
{"id":"vigor","type":"主動","name":"回息","detail":"9 魔力；0.9 秒詠唱，恢復 16 體力。"},
{"id":"stride","type":"主動","name":"輕風步","detail":"8 魔力；0.8 秒詠唱，6 秒內移動間隔減少 0.1 秒（最短 0.1 秒）。"},
{"id":"focus","type":"主動","name":"凝神","detail":"10 魔力；1 秒詠唱，8 秒內專注容量 +15，不增加並行通道數。"},
])
SKILLS.extend([
{"id":"great_cleave","type":"主動","name":"大劍・裂地橫斬","detail":"實驗場限定大劍。兩列三格寬斬擊；高體力成本與較長前搖。"},
{"id":"long_thrust","type":"主動","name":"長槍・穿陣突刺","detail":"實驗場限定長槍。直線四格攻擊，需精確面向。"},
{"id":"close_slash","type":"主動","name":"匕首・貼身快斬","detail":"實驗場限定匕首。近身低消耗短前搖，可快速收招。"},
{"id":"staff_circle","type":"主動","name":"法杖・環掃","detail":"實驗場限法杖。攻擊四方相鄰格，不分敵我。"}])
SKILLS.append({"id":"shadow_step","type":"主動","name":"瞬身・背位","detail":"實驗場匕首限定；8魔力，3格內移至獵獸背後合法位置，冷卻3.5秒。從攻擊預告格成功離開時造成短暫破綻。非正式魔法習得。"})
SKILLS.extend({"id":key,"type":"主動","name":spec["name"],"detail":f'{spec["mana"]} 魔力；{spec["ticks"]/10:g} 秒。'+spec["detail"]} for key,spec in {**PRIMITIVES,**NEW}.items())
SKILLS.extend([{"name":"負重影響（基礎規則）","type":"被動","detail":"總負重包含穿戴與內容物，超過承載力35%後逐步減速、增加移動體力消耗。"}])
from physical_techniques import describe
SKILLS.extend(describe())
SKILLS.append({"id":"sniper_shot","type":"主動","name":"精密弓・決勝射擊","detail":"狙擊手限定；需要高度測量技能40；基礎前搖1.8秒；大型場平地射程140格，威力高但收招長。"})
SKILLS.extend([{"id":"bow_shot","type":"主動","name":"弓・瞄準射擊","detail":"9格，前搖0.4秒；每箭消耗1支實體箭矢。"},{"id":"bow_power","type":"主動","name":"弓・蓄力射擊","detail":"12格，前搖0.9秒，高傷害。"},{"id":"bow_quick","type":"主動","name":"弓・迅射","detail":"6格，前搖0.2秒，低傷害。"}])
SKILLS.append({"id":"elevation_sense","type":"被動","name":"高度測量","detail":"狙擊手實驗預設60；大型戰場決勝射擊需熟練度40。以可見目標方向、距離及相對高度形成遊戲拋物線。未接入正式習得流程。"})
SKILLS.append({"id":"binding_sigil","type":"主動","name":"束域符印","detail":"大型場弓手的實驗輔助技；3次，8體力，延遲生效的可見範圍控制，不造成傷害。未接入正式物品製作。"})
for item in SKILLS:
    key=item.get("id")
    item["category"]="被動規則" if item["type"]=="被動" else "基礎術式" if key in PRIMITIVES or key in NEW else "複合魔法" if key in SPELLS else "物理戰技"
TALENTS=[{"name":"基本行動","detail":"移動優先；一般物理 1 通道＋魔法 1 通道，目前已實作。"},{"name":"魔法多通道才能（未解鎖）","detail":"設計中：同時詠唱 3–5 種魔法，仍需魔力、專注與施法條件。"},{"name":"物理多通道才能（未解鎖）","detail":"設計中：雙刀／暗器等 3–5 通道，仍受手部、武器與體力限制。與魔法多通道才能互斥。"}]
TALENTS.extend([{"name":"生活","detail":"設計分支：農業、製作、搬運、交易等。未實裝。"},{"name":"興趣","detail":"設計分支：音樂、閱讀、觀察、探索等。未實裝。"},{"name":"混合天賦／未知","detail":"至少兩個大類別的相關節點才可能衍生混合天賦；未知節點透過實踐、研究與驗證發現，不自動授予。尚未實裝。"}])
def catalog(w,cid):
    import storage
    objects=[{"name":o["label"],"detail":f"實體 ID：{o['id']}｜重量 {storage.weight(o):g}"+("｜上方有個記號："+o["mark"] if o.get("mark") else "")} for o in w.objects.values() if o["state"]=="carried" and o["owner"]==cid]
    c=w.characters[cid]
    return {"技能":SKILLS,"裝備":[{"name":"目前：無實體武器／護甲","detail":"本版仍使用原型近身戰技傷害公式（力量、DEX、blade 熟練度）；沒有已裝備武器。布衣與背包在道具頁顯示。武器、護甲獨立數值尚未完成。"}],"道具":objects or [{"name":"背包空","detail":"沒有隨身實體物品。"}],"天賦":TALENTS,"人物":[{"name":c.name,"detail":f"生命 {c.hp:g}｜體力 {c.stamina:g}/{c.max_stamina:g}｜魔力 {c.mana:g}/{c.attributes['MANA_CAP']:g}"},{"name":"能力值","detail":"、".join(f"{k} {v:g}" for k,v in c.attributes.items())},{"name":"技能熟練度","detail":"、".join(f"{k} {v:g}" for k,v in c.skills.items()) or "無"}]}

def profile(c):
    groups=[("體能與動作",{"STR":"力量","END":"耐力","CON":"體質","AGI":"敏捷","DEX":"靈巧","BAL":"平衡","REF":"反射","SPD":"速度"}),
    ("感官與認知",{"VIS":"視覺","HEA":"聽覺","SML":"嗅覺","TCH":"觸覺","TAS":"味覺","PER":"感知","SPA":"空間感","INT":"智力","MEM":"記憶","LRN":"學習","CRE":"創造","FOC":"專注","JDG":"判斷","ADP":"適應","PLN":"規劃","ITU":"直覺"}),
    ("意志與社交",{"WIL":"意志","RES":"韌性","SCT":"自制","PAT":"耐心","EMR":"情緒調節","CRG":"勇氣","CHA":"魅力","EMP":"同理","COM":"溝通","PSN":"說服","NEG":"談判","DCP":"欺瞞","LED":"領導","SOC":"社交"}),
    ("魔法能力",{"MANA_CAP":"魔力上限","MANA_REC":"魔力恢復","MANA_OUT":"魔力輸出","MANA_CTL":"魔力控制","MANA_SEN":"魔力感應"})]
    result=[{"name":name,"stats":[{"name":label+" "+key,"value":c.attributes[key]} for key,label in fields.items()]} for name,fields in groups]
    result.append({"name":"技能熟練度","stats":[{"name":({"blade":"刃器","night_survival":"夜間生存","farm":"農業"}.get(k,k)),"value":v} for k,v in sorted(c.skills.items())]})
    return {"name":c.name,"groups":result}
