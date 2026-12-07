"""New weapon-specific laboratory skills; no grants to story characters."""
# weapon, label, cost, windup, total, range, power, shape, effect
TECHNIQUES={
"sword_riposte":("short_sword","短劍・反擊刺",6,2,7,2,1.1,"line","counter"),
"sword_double":("short_sword","短劍・連環斬",7,3,8,2,1.12,"wide","tempo"),
"spear_lunge":("spear","長槍・穿陣長刺",11,4,12,4,1.18,"line","interrupt"),
"spear_stop":("spear","長槍・截擊",8,3,9,3,.9,"line","interrupt"),
"spear_sweep":("spear","長槍・橫掃",9,5,12,2,.85,"wide","push"),
"great_break":("greatsword","大劍・破甲斬",12,6,15,2,1.25,"line","armor"),
"great_pommel":("greatsword","大劍・柄擊",5,2,7,1,.6,"line","interrupt"),
"dagger_flurry":("dagger","匕首・疾連斬",6,2,6,1,1.1,"line","tempo"),
"dagger_backcut":("dagger","匕首・背襲",7,3,8,1,1.0,"line","rear"),
"staff_push":("staff","法杖・震退",7,3,9,2,.65,"line","push"),
"staff_jab":("staff","法杖・點刺",5,2,7,2,.7,"line","interrupt")}
BASIC={"hunt_strike","quick_cut","thrust","sweep"}
def price(verb,cost):return 0 if verb in BASIC else max(1,round(cost*.45))
def recover(c,n):c.stamina=min(c.max_stamina,c.stamina+n)
def effect(k):return TECHNIQUES[k][8] if k in TECHNIQUES else ""
def describe():
    labels={"counter":"精準防禦後增傷","tempo":"命中縮短收招","interrupt":"中斷無甲魔獸前搖","push":"擊退","armor":"破甲","rear":"背面增傷"}
    return [{"id":k,"type":"主動","name":r[1],"detail":f"實驗場限定 {r[0]}；基礎前搖 {r[3]/10:g} 秒，總動作 {r[4]/10:g} 秒，射程 {r[5]} 格；{labels[r[8]]}。"} for k,r in TECHNIQUES.items()]
