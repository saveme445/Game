extends RefCounted
const DEFAULTS={"hunt_strike":KEY_J,"hunt_heavy":KEY_K,"guard":KEY_L,"hunt_evade":KEY_SPACE,"enchant":KEY_1,"ward":KEY_2,"disrupt":KEY_3,"sequence":KEY_F,"rhythm":KEY_G,"quick_cut":0,"thrust":0,"sweep":0,"great_cleave":0,"long_thrust":0,"close_slash":0,"staff_circle":0,"shadow_step":0,"binding_sigil":0,"sniper_shot":0,"bow_shot":0,"bow_power":0,"bow_quick":0,"sword_riposte":0,"sword_double":0,"spear_stop":0,"spear_sweep":0,"great_break":0,"great_pommel":0,"dagger_flurry":0,"dagger_backcut":0,"staff_push":0,"staff_jab":0,"ember":KEY_4,"frost":KEY_5,"mend":KEY_6,"vigor":KEY_7,"stride":KEY_8,"focus":KEY_9,"fire_source":0,"gas_flow":0,"energy_transfer":0,"magic_circle":0,"amplify":0,"compress":0,"reshape":0,"heat_extract":0,"water_control":0,"phase_change":0,"material_bind":0,"energy_store":0,"trigger":0,"force_field":0,"impulse":0,"dissipate":0,"sense":0,"phase_mod":0,"counter_field":0,"bio_sense":0,"tissue_repair":0,"metabolic":0,"bio_energy":0,"pressure":0,"feedback":0,"attention":0}
const RESERVED=[KEY_W,KEY_A,KEY_S,KEY_D,KEY_Q,KEY_E,KEY_C,KEY_UP,KEY_DOWN,KEY_LEFT,KEY_RIGHT,KEY_SHIFT,KEY_TAB,KEY_F4,KEY_F5,KEY_ENTER,KEY_ESCAPE,KEY_CTRL,KEY_ALT,KEY_META,KEY_P,KEY_I,KEY_F6,KEY_F7,KEY_F8,KEY_F9,KEY_F10,KEY_F11,KEY_F12]
var keys:Dictionary=DEFAULTS.duplicate()
func conflicts()->Dictionary:
	var result={}
	for id in keys:
		var key=int(keys[id])
		if key==0:continue
		if key in RESERVED:
			result[id]="基本操作保留鍵"
			continue
		for other in keys:
			if id!=other and int(keys[other])==key:result[id]="重複設定"
	return result
func assign(id:String,key:int):
	if keys.has(id):keys[id]=key
func valid()->bool:return conflicts().is_empty()
func action_for(key:int)->String:
	if key==0 or key in RESERVED:return ""
	var match_id=""
	for id in keys:
		if int(keys[id])==key:
			if match_id!="":return ""
			match_id=id
	return match_id
func label(id:String)->String:
	var key=int(keys.get(id,0))
	return "未設定" if key==0 else OS.get_keycode_string(key)
func load_file(path:String):
	var cfg=ConfigFile.new()
	if cfg.load(path)!=OK:return
	for id in keys:
		var k=cfg.get_value("skills",id,DEFAULTS[id])
		if typeof(k)==TYPE_INT and k>=0:keys[id]=k
	if not valid():keys=DEFAULTS.duplicate()
func save_file(path:String)->bool:
	if not valid():return false
	var cfg=ConfigFile.new()
	for id in keys:cfg.set_value("skills",id,int(keys[id]))
	return cfg.save(path)==OK
