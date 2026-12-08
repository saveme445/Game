extends Node2D

const CELL = 24.0
const ORIGIN = Vector2(24, 86)
const HERO = [".....hhhhhh.....","....hhhhhhhh....","....hhsssshh....","....hssssssh....",".....ssesss.....","......ssss......","....aabbbbaa....","...aabbbbbbaa...","...asbbbbbbsa...","...asbbllbbsa...","....abbllbba....",".....dddddd.....",".....dd..dd.....",".....dd..dd.....","....ddd..ddd....","....ooo..ooo...."]
const BEAST = [".........w...w..........","........ww..ww..........","....wwwwwwwwwwww........","...wggwwggwwggwwg.......","..tgggggggggggggggg.....",".ttggggggggggggggegw....","tttgggggggggggggggggw...","..tggggggggggggggggggw..","...gggggggggggggggggww..","....ggggggggggggg.......","....ddggddgggddggdd.....","....ddd.dd...dd..dd.....","....dd..dd...dd..dd.....","...ddd.ddd..ddd.ddd....."]
var fx=preload("res://combat_fx.gd").new()
var fx_ring_frames=0
var observer_smoke_stage=0
var observer_pause_tick=-1
var sock = StreamPeerTCP.new()
var incoming = PackedByteArray()
var snapshot: Dictionary = {}
var drawn: Dictionary = {}
var sprites: Dictionary = {}
var elapsed_move = 0.0
var last_direction = Vector2i.ZERO
var clock = 0.0
var smoke = false
var smoke_started = false
var smoke_sent = false
var saw_parallel = false
var smoke_timeout = 0.0
var status_line = "連線中…"
var last_snapshot_at = 0.0
var last_snapshot_wall_ms:int=0
var received_snapshot_bytes=0
var connection_failed = false
var saw_reset = false
var font: Font
var terrain_layer: Node2D
var fog_alpha:Dictionary={}
var fog_scene:String=""
var view_origin=Vector2i.ZERO
var lobby_panel: PanelContainer
var detail_list: VBoxContainer
var current_tab = "技能"
var attribute_signature=""
var monster_picker:OptionButton
var ai_pickers:Dictionary={}
var ai_options:Dictionary={}
var combat_demo=false
var demo_stage=0
var demo_last_tick=-1
var demo_frame=0
var demo_busy=false
var combat_label_boxes:Array[Rect2]=[]
var sound=preload("res://combat_audio.gd").new()
var tape_render=false
var tape_last=-1
var tape_both=0
var demo_drawn_actors=0
var demo_draw_tick=-1
var demo_motion={}
var demo_previous=""
var demo_activity=0
var wire_requested=false
var wire_serial=-1
var monster_signature=""
var research_selected:Array=[]
var research_label:Label
var research_cast_button:Button
var research_active=false
var skill_filter="全部"
var lobby_loaded = false
var smoke_entered = false
var smoke_death_requested=false
var death_at:Dictionary={}
var death_pose_done:Dictionary={}
var profile_title:Label
var profile_summary:Label
var nav:Dictionary={}
const RESOURCE_KEYS=["hp","stamina","mana"]
const RESOURCE_COLORS=["#e57e78","#a8d18f","#9daeea"]
var resource_loss:Dictionary={}
var resource_changed:Dictionary={}
var resource_previous:Dictionary={}
var hud_draw_count=0
var chapter_panel:PanelContainer
var chapter_list:VBoxContainer
var chapter_draft:LineEdit
var chapter_reply:Label
var chapter_open=false
var dialogue_target=""
var chapter_smoke_stage=0
var replay_mode=false
var replay_entered=false
var replay_seq=-1
var replay_saved=false
var replay_capture_dir=""
var replay_captured:Dictionary={}
var replay_capture_busy=false
var replay_driver=preload("res://chapter_replay.gd").new()
var replay_frames=0
var replay_max_delta=0.0
var bindings=preload("res://skill_bindings.gd").new()
var capture_id=""
var binding_warning:Label
var binding_buttons:Dictionary={}
var settings_path="user://skill_keys.cfg"
var last_spin_at=0.0
var carry_signature=""
var display_facing=0.0
var facing_initialized=false

func _ready():
	Engine.max_fps=60
	last_snapshot_wall_ms=Time.get_ticks_msec()
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var cjk=SystemFont.new()
	cjk.font_names=PackedStringArray(["Noto Sans CJK TC","Microsoft JhengHei","PingFang TC","Noto Sans CJK SC"])
	font=cjk if cjk.has_char(0x6230) else ThemeDB.fallback_font
	if ResourceLoader.exists("res://fonts/NotoSansCJKtc-Regular.otf"):
		font=load("res://fonts/NotoSansCJKtc-Regular.otf")
	var ui_theme=Theme.new();ui_theme.default_font=font
	ThemeDB.get_default_theme().default_font=font
	if ("--combat-demo" in OS.get_cmdline_user_args() or "--chapter-replay" in OS.get_cmdline_user_args() or "--replay-render" in OS.get_cmdline_user_args()) and not font.has_char(0x6230):
		push_error("Missing Traditional Chinese glyph");get_tree().quit(22);return
	print("CLAUSUS_USER_DATA_DIR=",OS.get_user_data_dir())
	sound.setup(self)
	sprites["hero"] = pixel_sprite(HERO, {"h":Color("#55443b"),"s":Color("#e0ad85"),"b":Color("#d3aa62"),"d":Color("#34454c"),"a":Color("#adadb3"),"l":Color("#f1cf88"),"e":Color("#33333c"),"o":Color("#242a31")})
	sprites["npc"] = pixel_sprite(HERO, {"h":Color("#55443b"),"s":Color("#e0ad85"),"b":Color("#6996a6"),"d":Color("#34454c"),"a":Color("#adadb3"),"l":Color("#f1cf88"),"e":Color("#33333c"),"o":Color("#242a31")})
	sprites["beast"] = pixel_sprite(BEAST, {"w":Color("#bdc4ad"),"g":Color("#536a62"),"d":Color("#34473f"),"e":Color("#ffac50"),"t":Color("#65786e")})
	terrain_layer = Node2D.new()
	add_child(terrain_layer)
	terrain_layer.z_index = -1
	terrain_layer.draw.connect(draw_ground)
	terrain_layer.queue_redraw()
	build_lobby()
	build_chapter_panel()
	tape_render="--replay-render" in OS.get_cmdline_user_args()
	combat_demo="--combat-demo" in OS.get_cmdline_user_args()
	replay_mode="--chapter-replay" in OS.get_cmdline_user_args()
	smoke = "--smoke" in OS.get_cmdline_user_args() or replay_mode or combat_demo or tape_render
	if replay_mode:
		Engine.max_fps=120
		if DisplayServer.get_name()!="headless":
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
			# CI only: sample rendering, keep every authoritative simulation step.
			RenderingServer.render_loop_enabled=false
	var port = 18765
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--fps=") and not smoke:
			Engine.max_fps=clampi(int(arg.substr(6)),30,120)
		if arg.begins_with("--settings="):settings_path=arg.substr(11)
		if arg.begins_with("--capture-dir="):replay_capture_dir=arg.substr(14)
		if arg.begins_with("--port="):
			port = int(arg.substr(7))
	if not smoke:bindings.load_file(settings_path)
	var err = sock.connect_to_host("127.0.0.1",port)
	if err != OK:
		status_line = "無法連線，請先啟動 Python 引擎"
		if smoke: get_tree().quit(2)

func build_lobby():
	var layer=CanvasLayer.new()
	add_child(layer)
	lobby_panel=PanelContainer.new()
	layer.add_child(lobby_panel)
	lobby_panel.position=Vector2(24,86)
	lobby_panel.size=Vector2(918,530)
	var style=StyleBoxFlat.new()
	style.bg_color=Color("#1d2730")
	style.set_corner_radius_all(8)
	style.border_color=Color("#8a7958")
	style.set_border_width_all(2)
	style.set_content_margin_all(18)
	lobby_panel.add_theme_stylebox_override("panel",style)
	var column=VBoxContainer.new()
	column.add_theme_constant_override("separation",8)
	lobby_panel.add_child(column)
	var header=HBoxContainer.new()
	header.add_theme_constant_override("separation",14)
	column.add_child(header)
	var portrait=TextureRect.new()
	portrait.texture=sprites["hero"]
	portrait.texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	portrait.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	portrait.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	portrait.custom_minimum_size=Vector2(68,68)
	header.add_child(portrait)
	var profile=VBoxContainer.new()
	profile.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	header.add_child(profile)
	profile_title=Label.new()
	profile_title.text="冒險者整備"
	profile_title.add_theme_font_size_override("font_size",26)
	profile_title.add_theme_color_override("font_color",Color("#efd39b"))
	profile.add_child(profile_title)
	profile_summary=Label.new()
	profile_summary.text="荒野實驗場｜安全整備區"
	profile_summary.add_theme_font_size_override("font_size",18)
	profile.add_child(profile_summary)
	var status=Label.new()
	status.text="安全整備區\n尚未開始戰鬥"
	status.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
	status.add_theme_color_override("font_color",Color("#a6c7b2"))
	status.add_theme_font_size_override("font_size",18)
	header.add_child(status)
	binding_warning=Label.new()
	binding_warning.add_theme_color_override("font_color",Color("#ff8e81"))
	binding_warning.add_theme_font_size_override("font_size",18)
	column.add_child(binding_warning)
	var tabs=HBoxContainer.new()
	column.add_child(tabs)
	for category in ["技能","裝備","道具","天賦","人物"]:
		var button=Button.new()
		button.text=category
		button.add_theme_font_size_override("font_size",22)
		button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		button.pressed.connect(select_tab.bind(category))
		tabs.add_child(button)
		nav[category]=button
	var scroll=ScrollContainer.new()
	scroll.custom_minimum_size=Vector2(850,235)
	scroll.size_flags_vertical=Control.SIZE_EXPAND_FILL
	column.add_child(scroll)
	detail_list=VBoxContainer.new()
	detail_list.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	detail_list.add_theme_constant_override("separation",14)
	scroll.add_child(detail_list)
	var finisher_button=Button.new()
	finisher_button.text="破界者｜反界與星核終結"
	finisher_button.custom_minimum_size=Vector2(0,48)
	finisher_button.pressed.connect(enter_arena.bind("apex_finisher"))
	column.add_child(finisher_button)
	var apex_button=Button.new()
	apex_button.text="破界者｜全能角色體驗"
	apex_button.custom_minimum_size=Vector2(0,48)
	apex_button.add_theme_font_size_override("font_size",22)
	apex_button.pressed.connect(enter_arena.bind("apex_showcase"))
	column.add_child(apex_button)
	var featured=Button.new()
	featured.text="開始挑戰｜守住十二道術式（90秒）"
	featured.add_theme_font_size_override("font_size",22)
	featured.custom_minimum_size=Vector2(0,48)
	featured.pressed.connect(enter_arena.bind("ritual_challenge"))
	column.add_child(featured)
	var entries=HBoxContainer.new()
	column.add_child(entries)
	for entry in [["chapter","第一章：黎明之前"],["solo","單人獵獸"],["group","多人遭遇"],["rival","NPC 主動敵對"]]:
		var button=Button.new()
		button.text=entry[1]
		button.add_theme_font_size_override("font_size",20)
		button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		button.pressed.connect(enter_arena.bind(entry[0]))
		entries.add_child(button)
	monster_picker=OptionButton.new()
	monster_picker.add_item("棘脊獵獸")
	monster_picker.add_item("重甲棘脊獵獸")
	monster_picker.add_item("疾影裂爪獸")
	monster_picker.add_item("斷詠獵獸")
	monster_picker.add_item("岩脊守衛獸")
	monster_picker.add_item("疾風追獵獸")
	monster_picker.add_item("鐵角衝鋒獸")
	monster_picker.item_selected.connect(func(i):send_command({"action":"lab_monster","id":["ridgeback","elder","stalker","spell_hunter","sentinel","pursuer","ironhorn"][i]}))
	column.add_child(monster_picker)
	var ai_row=HBoxContainer.new()
	column.add_child(ai_row)
	var policy_ids=["baseline","classic","bt","utility","tuned:advanced","tuned:disciplined"]
	var policy_names=["基準","經典","行為樹","職業","進階實驗","節制實驗"]
	var descriptions=["固定規則：舊版對照，不含新戰術評分","經典：反應優先序與武器專技","行為樹：狀態黑板、搜索、防禦及位置查詢","職業：職業專技與術式效用評分，尚非正式學習模型","進階實驗：承諾戰技與速攻施法候選，非高手認證","節制實驗：只在破綻時承諾，嘗試區域陣"]
	for setting in [["lab_policy","PvE",policy_ids,policy_names],["duel_policy_a","PvP A",policy_ids,policy_names],["duel_policy_b","PvP B",policy_ids,policy_names],["duel_self","A 職業",["vanguard","skirmisher","arcanist","spellblade","archer","sniper","lancer","scout"],["重裝","游擊","魔術","魔劍","弓手","狙擊","槍士","斥侯"]],["duel_opponent","B 職業",["vanguard","skirmisher","arcanist","spellblade","archer","sniper","lancer","scout"],["重裝","游擊","魔術","魔劍","弓手","狙擊","槍士","斥侯"]]]:
		var label=Label.new();label.text=setting[1];ai_row.add_child(label)
		var picker=OptionButton.new();picker.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		var key:String=setting[0];var ids:Array=setting[2]
		for name in setting[3]:picker.add_item(name)
		if setting[0] in ["lab_policy","duel_policy_a","duel_policy_b"]:
			for i in range(descriptions.size()):picker.set_item_tooltip(i,descriptions[i])
			picker.tooltip_text="選擇控制器：基準／經典／行為樹／職業，不是難度等級"
		picker.item_selected.connect(func(i):send_command({"action":key,"id":ids[i]}))
		ai_pickers[key]=picker;ai_options[key]=ids;ai_row.add_child(picker)
	var observer_entries=HBoxContainer.new()
	column.add_child(observer_entries)
	for entry in [["observe","AI 示範"],["observe_rival","AI 決鬥"],["large","大型場"],["observe_large","大型 AI"],["pvp","AI PvP"],["pvp_large","遠距 PvP"],["observe_huge","超大型 AI"],["pvp_huge","超大型 PvP"],["mixed_huge","3隊＋10獸"],["raid_boss","3V1・裂域獸王（舊基準）"]]:
		var button=Button.new()
		button.text=entry[1]
		button.add_theme_font_size_override("font_size",18)
		button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		button.pressed.connect(enter_arena.bind(entry[0]))
		observer_entries.add_child(button)
	var survival_entries=HBoxContainer.new()
	column.add_child(survival_entries)
	for entry in [["raid_long","雙人逐點儀式"],["raid_chorus","十二人同步儀式"],["raid_twenty","20人・蝕界古龍"],["raid_breakthrough","20人・預備破界儀式"],["raid_endurance","20人・耐久討伐"],["raid_world_mixed","世界・混合"],["raid_world_shield","世界・重盾"],["raid_world_ranged","世界・遠程"],["raid_world_mobile","世界・機動"],["raid_world_hybrid","世界・跨職儀式"],["raid_solo","單人鍊成"],["open_survival_species","異種荒野・手動"],["open_survival_species_ai","異種荒野・AI"],["open_survival","荒野求生・手動"],["open_survival_ai","荒野求生・AI"]]:
		var button=Button.new()
		button.text=entry[1]
		button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		button.pressed.connect(enter_arena.bind(entry[0]))
		survival_entries.add_child(button)
	lobby_panel.hide()

func build_chapter_panel():
	var layer=CanvasLayer.new()
	add_child(layer)
	chapter_panel=PanelContainer.new()
	layer.add_child(chapter_panel)
	chapter_panel.position=Vector2(170,105)
	chapter_panel.size=Vector2(620,395)
	chapter_panel.add_theme_stylebox_override("panel",panel_style("#202d35","#b49a6a"))
	var box=VBoxContainer.new()
	chapter_panel.add_child(box)
	var header=HBoxContainer.new()
	box.add_child(header)
	var title=Label.new()
	title.text="附近互動"
	title.add_theme_font_size_override("font_size",24)
	title.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	header.add_child(title)
	var close=Button.new()
	close.text="關閉"
	close.pressed.connect(close_chapter_panel)
	header.add_child(close)
	var scroll=ScrollContainer.new()
	scroll.custom_minimum_size=Vector2(590,290)
	scroll.size_flags_vertical=Control.SIZE_EXPAND_FILL
	box.add_child(scroll)
	chapter_list=VBoxContainer.new()
	chapter_list.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	scroll.add_child(chapter_list)
	chapter_panel.hide()
func close_chapter_panel():
	research_active=false
	chapter_open=false
	chapter_panel.hide()
	dialogue_target=""
	send_command({"action":"dialog","target":null})
	get_viewport().gui_release_focus()
func show_training_panel():
	chapter_open=true
	chapter_panel.show()
	send_command({"action":"move_intent","direction":[0,0]})
	for child in chapter_list.get_children():
		chapter_list.remove_child(child);child.queue_free()
	var title=Label.new()
	title.text="戰鬥技巧實踐紀錄"
	title.add_theme_font_size_override("font_size",24)
	chapter_list.add_child(title)
	var names={"hunt_strike":"普通攻擊","hunt_heavy":"蓄力重擊","quick_cut":"迅擊","thrust":"突刺","sweep":"橫掃","guard":"方向格擋","hunt_evade":"有效閃避"}
	var counts:Dictionary=snapshot.get("training",{})
	var levels:Dictionary=snapshot.get("technique_levels",{})
	for key in names:
		var line=Label.new()
		line.text="%s｜有效練習 %d 次｜熟練 %.4f / 100" % [names[key],int(counts.get(key,0)),float(levels.get("technique_"+key,0))]
		line.add_theme_font_size_override("font_size",18)
		chapter_list.add_child(line)
	var note=Label.new()
	note.text="只在實際命中、格擋或閃避時記錄；空按不算。實驗場不會修改正式人物。"
	note.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	chapter_list.add_child(note)
func show_research_panel():
	chapter_open=true
	research_active=true
	chapter_panel.show()
	send_command({"action":"move_intent","direction":[0,0]})
	for child in chapter_list.get_children():
		chapter_list.remove_child(child);child.queue_free()
	var title=Label.new()
	title.text="魔法陣研究｜單層12節點"
	title.add_theme_font_size_override("font_size",22)
	chapter_list.add_child(title)
	var selected=Label.new()
	selected.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	chapter_list.add_child(selected)
	var options:Array=snapshot.get("research_nodes",[])
	var picker=OptionButton.new()
	for node in options:picker.add_item(node["name"])
	chapter_list.add_child(picker)
	var update_selection=func():
		var names:Array=[]
		for id in research_selected:
			for node in options:
				if node["id"]==id:names.append(node["name"])
		selected.text="%d / 12｜%s" % [research_selected.size(),"、".join(names)]
	update_selection.call()
	var row=HBoxContainer.new()
	chapter_list.add_child(row)
	var add=Button.new()
	add.text="加入術式"
	add.pressed.connect(func():
		if research_selected.size()<12 and picker.selected>=0:
			research_selected.append(options[picker.selected]["id"]);update_selection.call())
	row.add_child(add)
	var remove=Button.new()
	remove.text="移除最後"
	remove.pressed.connect(func():
		if not research_selected.is_empty():research_selected.pop_back();update_selection.call())
	row.add_child(remove)
	var clear=Button.new()
	clear.text="清空"
	clear.pressed.connect(func():research_selected.clear();update_selection.call())
	row.add_child(clear)
	var ai=CheckButton.new()
	ai.text="請AI世界管理員解釋（若有本地模型）"
	chapter_list.add_child(ai)
	var preview=Button.new()
	preview.text="驗證魔法陣"
	preview.pressed.connect(func():send_command({"action":"research_preview","nodes":research_selected,"ai":ai.button_pressed}))
	chapter_list.add_child(preview)
	research_label=Label.new()
	research_label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	chapter_list.add_child(research_label)
	research_cast_button=Button.new()
	research_cast_button.text="實際施展核准術式"
	research_cast_button.pressed.connect(func():send_command({"action":"research_cast"});close_chapter_panel())
	chapter_list.add_child(research_cast_button)
	update_research_panel()
func update_research_panel():
	if not research_active or not is_instance_valid(research_label):return
	var review:Dictionary=snapshot.get("research",{})
	var discovery=snapshot.get("discovery")
	research_label.text=str(review.get("reason","尚未驗證"))
	if discovery!=null:
		research_label.text+="\n%s｜%s 魔力｜%.1f 秒｜%s 專注\n%s" % [discovery["display_name"],discovery["mana"],float(discovery["ticks"])/10,discovery["focus"],discovery["story"]]
	research_cast_button.disabled=discovery==null or review.get("status")=="reviewing" or snapshot.get("lobby",false) or (discovery!=null and discovery["nodes"]!=research_selected)
func show_combo_panel():
	chapter_open=true
	chapter_panel.show()
	send_command({"action":"move_intent","direction":[0,0]})
	for child in chapter_list.get_children():
		chapter_list.remove_child(child);child.queue_free()
	var title=Label.new()
	title.text="雙術式｜連攜或雙輸出魔法陣"
	title.add_theme_font_size_override("font_size",22)
	chapter_list.add_child(title)
	if not snapshot.get("chapter",false):
		var builder=Button.new()
		builder.text="自由魔法陣研究"
		builder.pressed.connect(show_research_panel)
		chapter_list.add_child(builder)
	var recipes:Array=snapshot.get("fusion_options",[])
	if not recipes.is_empty():
		var header=Label.new()
		header.text="融合新術式｜依基礎知識形成新效果"
		chapter_list.add_child(header)
		for recipe in recipes:
			var use=Button.new()
			use.text="%s｜%s魔力｜%d節點" % [recipe["name"],recipe["mana"],recipe["nodes"].size()]
			use.tooltip_text=recipe["detail"]
			use.pressed.connect(func():
				send_command({"action":"magic_fusion","spell":recipe["id"]})
				close_chapter_panel())
			chapter_list.add_child(use)
			if not snapshot.get("chapter",false) and recipe["id"] in ["ice_floor","fire_fan"]:
				for size in [5,9]:
					var area_button=Button.new()
					area_button.text="%s｜%d×%d 區域陣" % [recipe["name"],size,size]
					area_button.pressed.connect(func():send_command({"action":"magic_mode","spell":recipe["id"],"mode":"normal","size":size});close_chapter_panel())
					chapter_list.add_child(area_button)
	var options:Array=snapshot.get("combo_options",[])
	if not snapshot.get("chapter",false) and not options.is_empty():
		var mode_spell=OptionButton.new();var mode_pick=OptionButton.new();var size_pick=OptionButton.new()
		for item in options:mode_spell.add_item(item["name"])
		for name in ["一般詠唱","速攻詠唱（增加消耗）","無詠唱（屏障／輕風步）","長詠唱（火矢／霜縛）","超長詠唱（火矢／霜縛）"]:mode_pick.add_item(name)
		for name in ["個人術式","5×5 固定陣（非擴大傷害）"]:size_pick.add_item(name)
		chapter_list.add_child(mode_spell);chapter_list.add_child(mode_pick);chapter_list.add_child(size_pick)
		var cast_button=Button.new();cast_button.text="選擇施法方式與規模"
		cast_button.pressed.connect(func():
			send_command({"action":"magic_mode","spell":options[mode_spell.selected]["id"],"mode":["normal","quick","silent","charged","overcharge"][mode_pick.selected],"size":[1,5][size_pick.selected]});close_chapter_panel())
		chapter_list.add_child(cast_button)
	if options.size()<2:
		var message=Label.new()
		message.text="需要至少兩種可施展的複合魔法。"
		chapter_list.add_child(message)
		return
	var first=OptionButton.new()
	var second=OptionButton.new()
	for item in options:
		var label="%s｜%s 魔力" % [item["name"],item["mana"]]
		first.add_item(label);second.add_item(label)
	chapter_list.add_child(first);chapter_list.add_child(second)
	second.select(1)
	var linked=CheckButton.new()
	linked.text="雙輸出魔法陣（同一詠唱，額外2魔力及專注）"
	chapter_list.add_child(linked)
	var button=Button.new()
	button.text="安排連攜"
	button.pressed.connect(func():
		if first.selected==second.selected:
			button.text="請選擇兩種不同魔法";return
		send_command({"action":"magic_link" if linked.button_pressed else "magic_combo","spells":[options[first.selected]["id"],options[second.selected]["id"]]})
		close_chapter_panel())
	chapter_list.add_child(button)
func show_chapter_panel():
	chapter_open=true
	chapter_panel.show()
	send_command({"action":"move_intent","direction":[0,0]})
	for child in chapter_list.get_children():
		chapter_list.remove_child(child);child.queue_free()
	var equipment_button=Button.new()
	equipment_button.text="裝備與隨身物品"
	equipment_button.add_theme_font_size_override("font_size",20)
	equipment_button.pressed.connect(show_chapter_gear)
	chapter_list.add_child(equipment_button)
	var skill_button=Button.new()
	skill_button.text="技能與魔法知識"
	skill_button.add_theme_font_size_override("font_size",20)
	skill_button.pressed.connect(show_chapter_skills)
	chapter_list.add_child(skill_button)
	for row in snapshot.get("choices",[]):
		var b=Button.new()
		b.text=row["label"]
		b.add_theme_font_size_override("font_size",20)
		b.pressed.connect(chapter_choose.bind(row["action"]))
		chapter_list.add_child(b)
	if chapter_list.get_child_count()==0:
		var info=Label.new()
		info.text="目前沒有附近行動。請靠近人物或物品。"
		chapter_list.add_child(info)
func skill_matches(item:Dictionary)->bool:
	return skill_filter=="全部" or str(item.get("category",""))==skill_filter
func skill_filter_bar(parent:VBoxContainer,chapter:bool):
	var filter=OptionButton.new()
	var categories=["全部","物理戰技","複合魔法","基礎術式","被動規則"]
	for name in categories:filter.add_item(name)
	filter.select(maxi(0,categories.find(skill_filter)))
	filter.item_selected.connect(func(index):
		skill_filter=categories[index]
		if chapter:show_chapter_skills()
		else:select_tab("技能"))
	parent.add_child(filter)
func show_chapter_skills():
	for child in chapter_list.get_children():
		chapter_list.remove_child(child);child.queue_free()
	skill_filter_bar(chapter_list,true)
	var understood:Dictionary=snapshot.get("knowledge",{}).get("sections",{})
	for item in snapshot.get("skills",[]):
		if not skill_matches(item):continue
		var line=Label.new()
		var id=str(item.get("id",""))
		var learned=bool(item.get("known",false))
		var key=bindings.label(id) if item.has("id") else "被動"
		line.text="%s  %s  %s" % [item["name"],"已掌握" if learned else "未習得",key]
		var v=snapshot.get("knowledge",{}).get("variants",{}).get(id)
		if v!=null:
			line.text+="（%d / %d 術式%s）" % [v["used"].size(),v["used"].size()+v["missing"].size(),"・重構" if learned and not v["full"] else ""]
			if learned and not v["full"]:line.text+="｜"+str(v["mode"])
		elif understood.has(id) and not learned:line.text+="（已研讀 %d 項）" % understood[id].size()
		line.add_theme_font_size_override("font_size",21)
		line.add_theme_color_override("font_color",Color("#c8a6e5") if v!=null and learned and not v["full"] else Color("#efd39b") if learned else Color("#87969b"))
		chapter_list.add_child(line)
		var detail=Label.new()
		detail.text=item["detail"]
		if v!=null and learned:
			var vals:Dictionary=v.get("metrics",{})
			var labels={"mana":"魔力","damage":"基礎傷害","slow":"緩速 Tick","duration":"持續 Tick","range":"射程","delay":"干擾 Tick","bonus":"增益","reduction":"減傷比例","heal":"生命恢復","restore":"體力恢復"}
			for metric in vals:detail.text+="\n"+str(labels.get(metric,metric))+"："+str(vals[metric])
		detail.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
		detail.add_theme_font_size_override("font_size",17)
		chapter_list.add_child(detail)
func show_chapter_gear():
	for child in chapter_list.get_children():
		chapter_list.remove_child(child);child.queue_free()
	build_gear(chapter_list)
	for item in snapshot.get("carry",{}).get("items",[]):
		var label=Label.new()
		label.text="%s｜重量 %.1f" % [item["name"],item["weight"]]
		label.add_theme_font_size_override("font_size",19)
		chapter_list.add_child(label)
func chapter_choose(action:Dictionary):
	if action["action"]=="talk":
		dialogue_target=action["target"]
		send_command({"action":"dialog","target":dialogue_target})
		for child in chapter_list.get_children():
			chapter_list.remove_child(child);child.queue_free()
		chapter_draft=LineEdit.new()
		chapter_draft.placeholder_text="輸入你想說的話"
		chapter_draft.max_length=240
		chapter_draft.add_theme_font_size_override("font_size",22)
		chapter_list.add_child(chapter_draft)
		chapter_reply=Label.new()
		chapter_reply.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
		chapter_reply.add_theme_font_size_override("font_size",20)
		chapter_list.add_child(chapter_reply)
		chapter_draft.text_submitted.connect(chapter_say)
		var submit=Button.new()
		submit.text="送出訊息"
		submit.pressed.connect(func():chapter_say(chapter_draft.text))
		chapter_list.add_child(submit)
		chapter_draft.grab_focus()
	else:
		send_command({"action":"chapter_action","value":action})
		close_chapter_panel()
func chapter_say(value:String):
	if value.strip_edges()=="" or dialogue_target=="":return
	send_command({"action":"chapter_action","value":{"action":"talk","target":dialogue_target,"text":value}})
	chapter_draft.clear()
	if is_instance_valid(chapter_reply):chapter_reply.text="訊息已送出…"
func panel_style(bg:String,border:String)->StyleBoxFlat:
	var s=StyleBoxFlat.new()
	s.bg_color=Color(bg)
	s.border_color=Color(border)
	s.set_border_width_all(1)
	s.set_corner_radius_all(5)
	s.set_content_margin_all(8)
	return s
func build_character():
	var setup:Dictionary=snapshot.get("build",{})
	if not setup.is_empty():
		var head=Label.new()
		head.text="實驗場能力配置｜自由調整，不影響正式人物"
		head.add_theme_font_size_override("font_size",22)
		detail_list.add_child(head)
		var presets=OptionButton.new()
		presets.add_item("選擇戰鬥流派")
		var choices:Array=setup["presets"]
		for item in choices:presets.add_item(item["name"])
		presets.item_selected.connect(func(index):
			if index>0:send_command({"action":"lab_preset","id":choices[index-1]["id"]}))
		detail_list.add_child(presets)
		var controls=GridContainer.new()
		controls.columns=3
		detail_list.add_child(controls)
		var editors:Dictionary={}
		var names={"STR":"力量","END":"耐力","CON":"體質","AGI":"敏捷","DEX":"靈巧","BAL":"平衡","REF":"反射","SPD":"速度","FOC":"專注","MANA_CAP":"魔力上限","MANA_OUT":"魔力輸出","MANA_CTL":"魔力控制","MANA_REC":"魔力恢復"}
		for key in setup["attributes"]:
			var line=VBoxContainer.new()
			line.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			controls.add_child(line)
			var label=Label.new()
			label.text=str(names.get(key,key))+" "+key
			line.add_child(label)
			var spin=SpinBox.new()
			spin.min_value=0
			spin.max_value=100
			spin.step=1
			spin.value=setup["attributes"][key]
			line.add_child(spin)
			editors[key]=spin
		var apply=Button.new()
		apply.text="套用能力值（恢復整備資源）"
		apply.pressed.connect(func():
			var values:Dictionary={}
			for key in editors:values[key]=int(editors[key].value)
			send_command({"action":"lab_attributes","values":values}))
		detail_list.add_child(apply)
	var row=HBoxContainer.new()
	detail_list.add_child(row)
	for meter in [["生命",snapshot.get("hp",0),snapshot.get("max_hp",100),"#d77b69"],["體力",snapshot.get("stamina",0),snapshot.get("max_stamina",100),"#a2c58c"],["魔力",snapshot.get("mana",0),snapshot.get("max_mana",1),"#a7a5e7"]]:
		var card=PanelContainer.new()
		card.add_theme_stylebox_override("panel",panel_style("#293640","#53646b"))
		card.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		row.add_child(card)
		var column=VBoxContainer.new()
		card.add_child(column)
		var title=Label.new()
		title.text="%s %.0f / %.0f" % [meter[0],meter[1],meter[2]]
		title.add_theme_font_size_override("font_size",20)
		column.add_child(title)
		var bar_node=ProgressBar.new()
		bar_node.show_percentage=false
		bar_node.max_value=maxf(1,float(meter[2]))
		bar_node.value=float(meter[1])
		bar_node.custom_minimum_size=Vector2(0,13)
		bar_node.add_theme_stylebox_override("background",panel_style("#172027","#172027"))
		bar_node.add_theme_stylebox_override("fill",panel_style(str(meter[3]),str(meter[3])))
		column.add_child(bar_node)
	for group in snapshot.get("profile",{}).get("groups",[]):
		var heading=Label.new()
		heading.text=group["name"]
		heading.add_theme_font_size_override("font_size",22)
		heading.add_theme_color_override("font_color",Color("#efd39b"))
		detail_list.add_child(heading)
		var grid=GridContainer.new()
		grid.columns=3
		grid.add_theme_constant_override("h_separation",8)
		grid.add_theme_constant_override("v_separation",5)
		detail_list.add_child(grid)
		for stat in group["stats"]:
			var card=PanelContainer.new()
			card.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			card.add_theme_stylebox_override("panel",panel_style("#293640","#465760"))
			grid.add_child(card)
			var line=HBoxContainer.new()
			card.add_child(line)
			var title=Label.new()
			title.text=stat["name"]
			title.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			title.add_theme_font_size_override("font_size",18)
			line.add_child(title)
			var value=Label.new()
			value.text="%.0f" % stat["value"]
			value.add_theme_color_override("font_color",Color("#efd39b"))
			value.add_theme_font_size_override("font_size",21)
			line.add_child(value)
func refresh_binding_rows():
	var conflicts:Dictionary=bindings.conflicts()
	for id in binding_buttons:
		var button:Button=binding_buttons[id]
		button.text="請按鍵…" if capture_id==id else bindings.label(id)
		button.modulate=Color("#ff7777") if conflicts.has(id) else Color.WHITE
	binding_warning.text="請修正紅色重複／保留鍵，才能離開技能頁。" if not conflicts.is_empty() else "按快捷鍵欄可重新設定；Backspace 清除，Esc 取消。" if current_tab=="技能" else ""
func begin_capture(id:String):
	capture_id=id
	refresh_binding_rows()
func clear_binding(id:String):
	bindings.assign(id,0);capture_id="";refresh_binding_rows()
func select_tab(category:String):
	if category!="技能" and not bindings.valid():
		refresh_binding_rows();return
	if category!="技能" and not smoke:bindings.save_file(settings_path)
	capture_id=""
	current_tab=category
	for name in nav:
		nav[name].add_theme_stylebox_override("normal",panel_style("#594936" if name==category else "#293640","#b69c69" if name==category else "#465760"))
	binding_buttons.clear()
	for child in detail_list.get_children():
		detail_list.remove_child(child)
		child.queue_free()
	if category=="天賦":
		var setup:Dictionary=snapshot.get("build",{})
		if not setup.is_empty():
			var heading=Label.new()
			heading.text="實驗場測試天賦｜三選一（非正式習得）"
			detail_list.add_child(heading)
			var choices:Array=setup["talents"]
			var chooser=OptionButton.new()
			for item in choices:chooser.add_item(item["name"])
			for i in range(choices.size()):
				if choices[i]["id"]==setup["talent"]:chooser.select(i)
			chooser.item_selected.connect(func(i):send_command({"action":"lab_talent","id":choices[i]["id"]}))
			detail_list.add_child(chooser)
		var tree:Array=snapshot.get("catalog",{}).get(category,[])
		if tree.size()<3:return
		var root_label=Label.new()
		root_label.text="基本行動（已實作）\n"+str(tree[0]["detail"])
		root_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		root_label.add_theme_font_size_override("font_size",20)
		root_label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
		detail_list.add_child(root_label)
		var branch_label=Label.new()
		branch_label.text="↙                         ↘\n兩種擴展才能互斥，只能持有其中一種"
		branch_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		branch_label.add_theme_font_size_override("font_size",20)
		detail_list.add_child(branch_label)
		var branches=HBoxContainer.new()
		detail_list.add_child(branches)
		for item in tree.slice(1,3):
			var panel=PanelContainer.new()
			panel.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			branches.add_child(panel)
			var col=VBoxContainer.new()
			panel.add_child(col)
			var name_label=Label.new()
			name_label.text=item["name"]
			name_label.add_theme_font_size_override("font_size",20)
			name_label.add_theme_color_override("font_color",Color("#cbb5ed"))
			col.add_child(name_label)
			var explanation=Label.new()
			explanation.text=item["detail"]
			explanation.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
			explanation.add_theme_font_size_override("font_size",19)
			col.add_child(explanation)
		for item in tree.slice(3):
			var extra=Label.new()
			extra.text=str(item["name"])+"｜"+str(item["detail"])
			extra.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
			extra.add_theme_font_size_override("font_size",19)
			detail_list.add_child(extra)
		refresh_binding_rows()
		return
	if category=="人物":
		build_character()
		refresh_binding_rows()
		return
	if category=="裝備":
		build_gear(detail_list)
		refresh_binding_rows()
		return
	if category=="道具":
		build_carry()
		refresh_binding_rows()
		return
	if category=="技能":skill_filter_bar(detail_list,false)
	for item in snapshot.get("catalog",{}).get(category,[]):
		if category=="技能" and not skill_matches(item):continue
		var title=Label.new()
		title.text=str(item["name"])+("  ["+str(item.get("type",""))+"]" if category=="技能" else "")
		title.add_theme_font_size_override("font_size",22)
		title.add_theme_color_override("font_color",Color("#f1d59d"))
		var panel=PanelContainer.new()
		panel.add_theme_stylebox_override("panel",panel_style("#293640","#465760"))
		detail_list.add_child(panel)
		var stack=VBoxContainer.new()
		panel.add_child(stack)
		var row=HBoxContainer.new()
		stack.add_child(row)
		title.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		row.add_child(title)
		if category=="技能" and item.has("id"):
			var id:String=item["id"]
			var button=Button.new()
			button.custom_minimum_size=Vector2(130,32)
			button.pressed.connect(begin_capture.bind(id))
			row.add_child(button);binding_buttons[id]=button
			var clear=Button.new()
			clear.text="清除";clear.pressed.connect(clear_binding.bind(id))
			row.add_child(clear)
		var desc=Label.new()
		desc.text=item["detail"]
		desc.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
		desc.add_theme_font_size_override("font_size",18)
		stack.add_child(desc)
	refresh_binding_rows()

func build_gear(parent:VBoxContainer):
	var setup:Dictionary=snapshot.get("build",{})
	if not setup.is_empty():
		var title=Label.new()
		title.text="測試武器｜選擇一件，不增加整套負重"
		parent.add_child(title)
		var kits:Array=setup["kits"]
		var kit=OptionButton.new()
		for item in kits:kit.add_item(item["name"])
		for i in range(kits.size()):
			if kits[i]["id"]==setup["kit"]:kit.select(i)
		kit.item_selected.connect(func(i):send_command({"action":"lab_kit","id":kits[i]["id"]}))
		parent.add_child(kit)
	for slot in snapshot.get("gear",[]):
		var header=Label.new()
		header.text=str(slot["name"])+"｜"+str(slot["label"])
		header.add_theme_font_size_override("font_size",22)
		header.add_theme_color_override("font_color",Color("#efd39b"))
		parent.add_child(header)
		var choose=OptionButton.new()
		choose.add_theme_font_size_override("font_size",20)
		parent.add_child(choose)
		var ids:Array=[null]
		choose.add_item("卸下")
		for item in slot["available"]:
			ids.append(item["id"])
			choose.add_item(str(item["name"])+"｜"+str(item["detail"]))
		choose.select(maxi(0,ids.find(slot["equipped"])))
		choose.item_selected.connect(equip_item.bind(slot["slot"],ids))
func equip_item(index:int,slot:String,ids:Array):
	send_command({"action":"equip","slot":slot,"id":ids[index]})
func build_carry():
	var data:Dictionary=snapshot.get("carry",{})
	var summary=Label.new()
	summary.text="總負重 %.1f / %.1f｜超額負擔 %.0f%%" % [data.get("load",0),data.get("capacity",0),100*data.get("burden",0)]
	summary.add_theme_font_size_override("font_size",22)
	detail_list.add_child(summary)
	var message=Label.new()
	message.text=str(snapshot.get("pack_notice",""))
	message.add_theme_font_size_override("font_size",18)
	detail_list.add_child(message)
	for bag in data.get("containers",[]):
		var label=Label.new()
		label.text="%s｜自身重量 %.1f｜夾層 %.1f / %.1f｜%s受擊可能掉落" % [bag["name"],bag["weight"],bag["used"],bag["capacity"],"背面" if bag["side"]=="rear" else "正面"]
		label.add_theme_font_size_override("font_size",19);detail_list.add_child(label)
	for item in data.get("items",[]):
		var row=HBoxContainer.new();detail_list.add_child(row)
		var label=Label.new()
		label.text="%s ×1｜重量 %.1f%s" % [item["name"],item["weight"],"｜記號："+str(item["mark"]) if item.get("mark")!=null else ""]
		label.add_theme_font_size_override("font_size",19);label.size_flags_horizontal=Control.SIZE_EXPAND_FILL;row.add_child(label)
		var choose=OptionButton.new();row.add_child(choose)
		var choices:Array=[null]
		choose.add_item("手持／外露")
		for bag in data.get("containers",[]):
			choices.append(bag["id"]);choose.add_item(bag["name"])
		choose.select(maxi(0,choices.find(item.get("container"))))
		choose.item_selected.connect(pack_item.bind(item["id"],choices))
func pack_item(index:int,id:String,choices:Array):
	send_command({"action":"pack","id":id,"container":choices[index]})
func enter_arena(mode:String)->bool:
	if not bindings.valid():
		refresh_binding_rows();return false
	if not smoke and not bindings.save_file(settings_path):
		binding_warning.text="無法儲存鍵位設定。";return false
	capture_id=""
	send_command({"action":"enter","scenario":mode})
	get_viewport().gui_release_focus()
	return true

func pixel_sprite(rows: Array, colors: Dictionary) -> ImageTexture:
	var img = Image.create_empty(rows[0].length(),rows.size(),false,Image.FORMAT_RGBA8)
	img.fill(Color.TRANSPARENT)
	for y in range(rows.size()):
		for x in range(rows[y].length()):
			var ch = rows[y][x]
			if colors.has(ch): img.set_pixel(x,y,colors[ch])
	return ImageTexture.create_from_image(img)

func send_command(command: Dictionary):
	if sock.get_status()==StreamPeerTCP.STATUS_CONNECTED:
		sock.put_data((JSON.stringify(command)+"\n").to_utf8_buffer())

func _input(event):
	if capture_id=="" or not snapshot.get("lobby",false) or not event is InputEventKey or not event.pressed or event.echo:return
	var code:int=event.physical_keycode
	if code!=KEY_ESCAPE:bindings.assign(capture_id,0 if code==KEY_BACKSPACE else code)
	capture_id="";refresh_binding_rows()
	get_viewport().set_input_as_handled()

func _unhandled_key_input(event):
	if not event is InputEventKey or not event.pressed or event.echo: return
	var code = event.physical_keycode
	if code==KEY_F3:
		sound.muted=not sound.muted;return
	if code==KEY_F4:
		if DisplayServer.get_name()!="headless":
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if DisplayServer.window_get_mode()==DisplayServer.WINDOW_MODE_FULLSCREEN else DisplayServer.WINDOW_MODE_FULLSCREEN)
		return
	if snapshot.has("replay_info"):
		if code==KEY_SPACE:send_command({"action":"replay_pause"})
		elif code==KEY_LEFT:send_command({"action":"replay_seek","offset":-50})
		elif code==KEY_RIGHT:send_command({"action":"replay_seek","offset":50})
		elif code==KEY_1:send_command({"action":"replay_speed","speed":0.5})
		elif code==KEY_2:send_command({"action":"replay_speed","speed":1})
		elif code==KEY_3:send_command({"action":"replay_speed","speed":2})
		elif code==KEY_4:send_command({"action":"replay_speed","speed":4})
		elif code==KEY_ESCAPE:get_tree().quit()
		return
	if snapshot.get("apex",{}).get("finisher")!=null and code in [KEY_1,KEY_2,KEY_3]:
		send_command({"action":"finisher","skill":["crescent","decoy","barrier"][[KEY_1,KEY_2,KEY_3].find(code)]});return
	if snapshot.has("apex") and code in [KEY_1,KEY_2,KEY_3,KEY_4]:
		send_command({"action":"apex_spell","spell":["flame","frost","thunder","starcore"][[KEY_1,KEY_2,KEY_3,KEY_4].find(code)]});return
	if snapshot.has("apex") and code==KEY_F8:
		send_command({"action":"scout_blink"});return
	if snapshot.has("endurance") and code==KEY_F6:
		ritual_quality=(ritual_quality+1)%3;return
	if snapshot.get("endurance",{}).get("world_raid",false) and code==KEY_F12:
		send_command({"action":"observer_takeover"});return
	if snapshot.get("observer","off")!="off":
		if code==KEY_F11:send_command({"action":"observer_pause"})
		elif code==KEY_F12:send_command({"action":"observer_takeover"})
		elif code==KEY_F8:send_command({"action":"observer_pov"})
		elif code==KEY_F5:send_command({"action":"reset"})
		return
	if code==KEY_I and not snapshot.get("chapter",false) and not snapshot.get("lobby",true):
		if chapter_open:close_chapter_panel()
		else:show_training_panel()
		return
	if code==KEY_F10 and not snapshot.get("chapter",false):
		if chapter_open:close_chapter_panel()
		else:show_research_panel()
		return
	if snapshot.get("lobby",true):return
	if code==KEY_F9:
		if chapter_open:close_chapter_panel()
		else:show_combo_panel()
		return
	if chapter_open and not snapshot.get("chapter",false):
		if code==KEY_ESCAPE:close_chapter_panel()
		return
	if snapshot.get("chapter",false):
		if code==KEY_I or code==KEY_ESCAPE:
			if chapter_open:close_chapter_panel()
			elif code==KEY_I:show_chapter_panel()
			return
		if chapter_open:return
		if code==KEY_F6:send_command({"action":"save"});return
		if code==KEY_F7:send_command({"action":"load"});return
		if code==KEY_F8:
			var speed=int(snapshot.get("speed",1))
			send_command({"action":"speed","value":5 if speed==1 else 20 if speed==5 else 1});return
	var turns={KEY_Q:-1,KEY_E:1}
	var aims={KEY_UP:[0,-1],KEY_DOWN:[0,1],KEY_LEFT:[-1,0],KEY_RIGHT:[1,0]}
	if turns.has(code):
		send_command({"action":"turn","amount":turns[code]});last_spin_at=clock;return
	if aims.has(code):
		send_command({"action":"aim","direction":aims[code]});return
	if code==KEY_R and snapshot.has("survival"):
		send_command({"action":"camp_rest"});return
	if code==KEY_C:
		send_command({"action":"auto_face"});return
	if code==KEY_P:
		var hero_tile:Array=[]
		for person in snapshot.get("people",[]):
			if person["id"]==snapshot["actor"]:hero_tile=person["tile"]
		if hero_tile.size()==2:
			for drop in snapshot.get("drops",[]):
				if absf(drop["tile"][0]-hero_tile[0])+absf(drop["tile"][1]-hero_tile[1])<=1:
					send_command({"action":"pickup","id":drop["id"]});break
		return
	if code==KEY_F5:send_command({"action":"reset"});return
	if snapshot.get("special")!=null:
		if code in [KEY_J,KEY_K,KEY_L,KEY_SPACE]:send_command({"action":"special_press","key":OS.get_keycode_string(code)})
		return
	if code==KEY_TAB:send_command({"action":"lock"});return
	if code==KEY_F6 and not snapshot.get("chapter",false):send_command({"action":"conceal"});return
	if code==KEY_F7 and not snapshot.get("chapter",false):send_command({"action":"place_snare"});return
	if code==KEY_F8 and not snapshot.get("chapter",false) and snapshot.get("scout",false):send_command({"action":"scout_blink"});return
	var action=bindings.action_for(code)
	if action in ["sequence","rhythm"]:send_command({"action":"special","mode":action})
	elif action in ["enchant","ward","disrupt","ember","frost","mend","vigor","stride","focus","fire_source","gas_flow","energy_transfer","magic_circle","amplify","compress","reshape","heat_extract","water_control","phase_change","material_bind","energy_store","trigger","force_field","impulse","dissipate","sense","phase_mod","counter_field","bio_sense","tissue_repair","metabolic","bio_energy","pressure","feedback","attention"]:send_command({"action":"magic","spell":action})
	elif action!="":send_command({"action":action})

func _process(delta):
	clock += delta
	var scene_key:String=str(snapshot.get("scenario",""))+":"+str(snapshot.get("actor",""))
	if scene_key!=fog_scene:
		fog_scene=scene_key;fog_alpha.clear();raid_drawn.clear()
	var fog_data:Dictionary=snapshot.get("terrain_view",{})
	var hidden:Dictionary={}
	for cell in fog_data.get("fog",[]):hidden[Vector2i(int(cell[0]),int(cell[1]))]=true
	var next_fog:Dictionary={}
	for cell in fog_data.get("cells",[]):
		var key=Vector2i(int(cell[0]),int(cell[1]))
		var target:float=.46 if hidden.has(key) else 0.0
		next_fog[key]=move_toward(float(fog_alpha.get(key,target)),target,delta*2.3)
	fog_alpha=next_fog
	sock.poll()
	if sock.get_status()==StreamPeerTCP.STATUS_CONNECTED:
		if not wire_requested:
			wire_requested=true;send_command({"action":"wire_delta"})
		var n = sock.get_available_bytes()
		if n>0:
			var result = sock.get_data(n)
			if result[0]==OK:
				incoming.append_array(result[1])
				received_snapshot_bytes+=result[1].size()
			else:push_warning("CLAUSUS_TCP_READ "+str(result[0]))
		while true:
			var end = incoming.find(10)
			if end<0:break
			var parsed = JSON.parse_string(incoming.slice(0,end).get_string_from_utf8())
			incoming = incoming.slice(end+1)
			if parsed is Dictionary:
				if parsed.get("wire","")=="full":
					wire_serial=int(parsed["serial"]);parsed=parsed["data"]
				elif parsed.get("wire","")=="delta":
					if int(parsed["base"])!=wire_serial:
						send_command({"action":"wire_full"});continue
					wire_serial=int(parsed["serial"])
					var merged:Dictionary=snapshot.duplicate(true)
					for key in parsed["remove"]:merged.erase(key)
					merged.merge(parsed["set"],true);parsed=merged
				if snapshot.is_empty():print("CLAUSUS_FIRST_CLIENT_SNAPSHOT bytes=",received_snapshot_bytes)
				last_snapshot_wall_ms=Time.get_ticks_msec()
				if snapshot.get("terrain",[])!=parsed.get("terrain",[]):terrain_layer.queue_redraw()
				if int(parsed.get("tick",0))<int(snapshot.get("tick",0)) or parsed.get("lobby",false)!=snapshot.get("lobby",true) or parsed.get("location","")!=snapshot.get("location",""):
					if chapter_open:close_chapter_panel()
					drawn.clear();facing_initialized=false;death_at.clear();death_pose_done.clear();sound.reset()
					resource_loss.clear();resource_changed.clear();resource_previous.clear()
				if not parsed.get("lobby",false):
					for key in RESOURCE_KEYS:
						var value=float(parsed.get(key,0))
						var old=float(resource_previous.get(key,value))
						if value<old:
							var age=clock-float(resource_changed.get(key,-100))
							var prior=lerpf(float(resource_loss.get(key,old)),old,clampf(age/.65,0,1))
							resource_loss[key]=maxf(old,prior)
							resource_changed[key]=clock
						resource_previous[key]=value
				if not parsed.get("lobby",false):
					for cid in parsed.get("corpses",{}):
						if not death_at.has(cid):death_at[cid]=clock
					if parsed.get("beast_hp",0)<=0 and snapshot.get("beast_hp",0)>0 and parsed.get("scenario")!="rival":death_at["beast"]=clock
				snapshot = parsed
				if not smoke:sound.consume(snapshot)
				update_view_origin()
				if research_active:update_research_panel()
				if chapter_open and dialogue_target!="" and is_instance_valid(chapter_reply):
					chapter_reply.text=str(snapshot.get("dialogue_reply",""))
				if snapshot.get("lobby",false):
					profile_title.text=str(snapshot.get("profile",{}).get("name","Alden"))+"  /  戰鬥測試人物"
					profile_summary.text="生命 %.0f / %.0f    體力 %.0f / %.0f    魔力 %.0f / %.0f" % [snapshot["hp"],snapshot.get("max_hp",100),snapshot["stamina"],snapshot["max_stamina"],snapshot["mana"],snapshot["max_mana"]]
				lobby_panel.visible=bool(snapshot.get("lobby",false))
				if lobby_panel.visible and not lobby_loaded:
					select_tab(current_tab);lobby_loaded=true
				elif not lobby_panel.visible:lobby_loaded=false
				var new_carry=str(snapshot.get("carry",{}))+":"+str(snapshot.get("pack_revision",0))
				if lobby_panel.visible and current_tab in ["道具","裝備"] and new_carry!=carry_signature:select_tab(current_tab)
				carry_signature=new_carry
				var signature=str(snapshot.get("build",{}).get("attributes",{}))
				if lobby_panel.visible and current_tab=="人物" and signature!=attribute_signature:select_tab("人物")
				attribute_signature=signature
				var monster_id=str(snapshot.get("monster_choice","ridgeback"))
				if snapshot.get("lobby",false):
					for key in ai_pickers:
						var selected=ai_options[key].find(snapshot.get("ai_settings",{}).get(key,""))
						if selected>=0:ai_pickers[key].select(selected)
				if monster_picker!=null and monster_id!=monster_signature:monster_picker.select(maxi(0,["ridgeback","elder","stalker","spell_hunter","sentinel","pursuer","ironhorn"].find(monster_id)))
				monster_signature=monster_id
				last_snapshot_at = clock
				status_line = "已連線｜本地世界引擎"
	elif sock.get_status()==StreamPeerTCP.STATUS_ERROR or sock.get_status()==StreamPeerTCP.STATUS_NONE:
		status_line = "引擎未連線"
	if Time.get_ticks_msec()-last_snapshot_wall_ms>(15000 if snapshot.is_empty() else 5000) and not connection_failed:
		connection_failed=true
		status_line="連線逾時：請關閉視窗並查看本次 run_logs"
		push_error("Bridge snapshot timeout: status="+str(sock.get_status())+" received_bytes="+str(received_snapshot_bytes)+" buffered="+str(incoming.size()))
	if connection_failed:
		queue_redraw()
		if smoke:get_tree().quit(4)
		return
	if not snapshot.is_empty():
		for person in snapshot.get("people",[]):
			var id = person["id"]
			var target = tile(person["tile"])
			if snapshot.has("endurance"):
				var raid_target:Vector2=endurance_point(person["tile"])
				var prior:Vector2=raid_drawn.get(id,raid_target)
				raid_drawn[id]=raid_target if prior.distance_to(raid_target)>25 else prior.lerp(raid_target,minf(1.0,delta*16.0))
			drawn[id] = drawn.get(id,target).lerp(target,minf(1.0,delta*14))
			if id==snapshot["actor"]:
				var direction=Vector2(person["facing"][0],person["facing"][1])
				if not facing_initialized:display_facing=direction.angle();facing_initialized=true
				display_facing=lerp_angle(display_facing,direction.angle(),minf(1.0,delta*16))
		if snapshot.get("beast")!=null:
			var target = tile(snapshot["beast"])
			drawn["beast"] = drawn.get("beast",target).lerp(target,minf(1.0,delta*14))
		if not smoke and snapshot.get("observer","off")=="off" and not chapter_open and not snapshot.get("lobby",true) and get_window().has_focus() and clock-last_spin_at>=.2:
			var left=Input.is_physical_key_pressed(KEY_Q)
			var right=Input.is_physical_key_pressed(KEY_E)
			if left!=right:
				send_command({"action":"turn","amount":-1 if left else 1});last_spin_at=clock
		if snapshot.has("challenge") and not smoke and not snapshot.get("lobby",true) and get_window().has_focus() and Input.is_physical_key_pressed(KEY_L) and clock-last_challenge_guard>=.75:
			send_command({"action":"guard"});last_challenge_guard=clock
		elapsed_move += delta
		if elapsed_move>=0.10 and not smoke and snapshot.get("observer","off")=="off" and not snapshot.get("lobby",true):
			elapsed_move = 0
			var d = Vector2i.ZERO
			if Input.is_physical_key_pressed(KEY_W):d=Vector2i.UP
			elif Input.is_physical_key_pressed(KEY_S):d=Vector2i.DOWN
			elif Input.is_physical_key_pressed(KEY_A):d=Vector2i.LEFT
			elif Input.is_physical_key_pressed(KEY_D):d=Vector2i.RIGHT
			if not get_window().has_focus() or chapter_open:d=Vector2i.ZERO
			if d!=Vector2i.ZERO or d!=last_direction:
				send_command({"action":"move_intent","direction":[d.x,d.y],"sprint":Input.is_physical_key_pressed(KEY_SHIFT)})
			last_direction=d
		if tape_render:
			queue_redraw()
			drive_tape_render();return
		if combat_demo:
			queue_redraw()
			drive_combat_demo();return
		if replay_mode:
			replay_frames+=1
			replay_max_delta=maxf(replay_max_delta,delta)
			drive_chapter_replay()
			queue_redraw()
			return
		if smoke and chapter_smoke_stage==0 and snapshot.get("lobby",false):
			chapter_smoke_stage=1
			enter_arena("chapter")
		if smoke and snapshot.get("chapter",false) and chapter_smoke_stage==1:
			if snapshot.get("phase")!="announced" or snapshot.get("minute",0)<480 or snapshot.get("fields",{}).get("allocated",0)!=6:
				get_tree().quit(13);return
			chapter_smoke_stage=2
			show_chapter_panel()
			if chapter_list.get_child_count()==0:get_tree().quit(14);return
			close_chapter_panel()
			send_command({"action":"save"})
		if smoke and snapshot.get("chapter",false) and chapter_smoke_stage==2 and str(snapshot.get("notice","")).contains("已儲存"):
			chapter_smoke_stage=3
			send_command({"action":"load"})
		if smoke and snapshot.get("chapter",false) and chapter_smoke_stage==3 and str(snapshot.get("notice","")).contains("已讀取"):
			chapter_smoke_stage=4
			send_command({"action":"reset"})
		if smoke and chapter_smoke_stage==4 and snapshot.get("lobby",false) and not smoke_entered:
			smoke_entered=true
			select_tab("技能")
			if detail_list.get_child_count()<2:get_tree().quit(6);return
			select_tab("天賦")
			if detail_list.get_child_count()<6:get_tree().quit(7);return
			select_tab("技能")
			bindings.assign("guard",KEY_J)
			select_tab("人物")
			if current_tab!="技能" or bindings.action_for(KEY_J)!="" or enter_arena("solo"):get_tree().quit(8);return
			bindings.assign("guard",0)
			if not bindings.valid():get_tree().quit(9);return
			bindings.assign("guard",KEY_L)
			bindings.assign("hunt_heavy",KEY_H)
			if bindings.action_for(KEY_K)!="" or bindings.action_for(KEY_H)!="hunt_heavy":get_tree().quit(11);return
			select_tab("人物")
			if detail_list.get_child_count()<3:get_tree().quit(12);return
			select_tab("道具")
			if detail_list.get_child_count()<3:get_tree().quit(10);return
			enter_arena("solo")
		if smoke and chapter_smoke_stage==4 and snapshot.get("scenario")=="solo" and not smoke_sent:
			smoke_sent=true
			var key=InputEventKey.new()
			key.pressed=true;key.physical_keycode=KEY_H
			_unhandled_key_input(key)
			send_command({"action":"move_intent","direction":[-1,0]})
			key.physical_keycode=KEY_1
			_unhandled_key_input(key)
			key.physical_keycode=KEY_E
			_unhandled_key_input(key)
		if smoke and snapshot.get("cast")!=null and str(snapshot.get("stage","")).contains("出招"):
			saw_parallel=true
		if smoke and not smoke_death_requested and int(snapshot.get("move_attack_ticks",0))>0 and int(snapshot.get("parallel_ticks",0))>0 and (snapshot.get("effects",{}).has("enchant") or snapshot.get("magic_note","")=="附魔完成"):
			smoke_death_requested=true
			send_command({"action":"smoke_death_probe"})
		if smoke and observer_smoke_stage==0 and smoke_death_requested and snapshot.get("hp",100)<=0 and death_pose_done.get(snapshot.get("actor","a"),false) and hud_draw_count>=3 and fx_ring_frames>0:
			observer_smoke_stage=1
			send_command({"action":"reset"})
		if smoke and observer_smoke_stage==1 and snapshot.get("lobby",false):
			observer_smoke_stage=2
			enter_arena("observe")
		if smoke and observer_smoke_stage==2 and snapshot.get("observer","off")=="mixed" and snapshot.get("cast_visual")!=null and int(snapshot.get("observer_actions",0))>0:
			observer_smoke_stage=3
			send_command({"action":"observer_pause"})
		if smoke and observer_smoke_stage==3 and snapshot.get("observer_paused",false):
			observer_smoke_stage=4
			observer_pause_tick=int(snapshot["tick"])
			send_command({"action":"observer_takeover"})
		if smoke and observer_smoke_stage==4 and snapshot.get("observer","off")=="off" and int(snapshot.get("tick",0))>observer_pause_tick:
			print("GODOT_BRIDGE_OK: remapped keyboard, parallel cast, magic ring, death pose, observer pause and takeover")
			get_tree().quit(0)
	if smoke:
		smoke_timeout+=delta
		if smoke_timeout>34:
			push_error("Godot bridge smoke timed out: "+str(snapshot))
			get_tree().quit(3)
	queue_redraw()

func capture_replay(name:String):
	replay_captured[name]=true
	if replay_capture_dir=="" or DisplayServer.get_name()=="headless":return
	replay_capture_busy=true
	queue_redraw()
	RenderingServer.render_loop_enabled=true
	await RenderingServer.frame_post_draw
	var img=get_viewport().get_texture().get_image()
	RenderingServer.render_loop_enabled=false
	if img==null or img.is_empty() or img.save_png(replay_capture_dir.path_join(name+".png"))!=OK:
		push_error("Chapter screenshot failed: "+name)
		get_tree().quit(20)
	replay_capture_busy=false
func drive_chapter_replay():
	if clock>240:
		push_error("Chapter Godot replay timeout: tick="+str(snapshot.get("tick"))+" minute="+str(snapshot.get("minute"))+" seq="+str(snapshot.get("seq"))+" captures="+str(replay_captured)+" frames="+str(replay_frames))
		get_tree().quit(21);return
	if replay_capture_busy:return
	if snapshot.get("lobby",false):
		if not replay_entered:
			replay_entered=true
			enter_arena("chapter")
		return
	if not snapshot.get("chapter",false):return
	var seq=int(snapshot["seq"])
	if seq==replay_seq:return
	var phase=str(snapshot["phase"])
	var minute=int(snapshot["minute"])
	var stage_name="village" if phase=="announced" else "dawn" if phase=="ended" else "night" if minute>=1200 else "hunt"
	if snapshot.get("returned",false):stage_name="returned"
	if not replay_captured.has(stage_name):
		capture_replay(stage_name)
		if replay_capture_busy:return
	if float(snapshot["hp"])<=0:
		push_error("Chapter Godot replay character died: "+str(minute))
		get_tree().quit(22);return
	if snapshot.get("returned",false):
		print("GODOT_CHAPTER_REPLAY_OK minute=",minute," hp=",snapshot["hp"]," stamina=",snapshot["stamina"]," frames=",replay_frames," max_frame_delta=",replay_max_delta)
		get_tree().quit(0);return
	replay_seq=seq
	if seq==1:send_command({"action":"speed","value":20})
	if minute>=1200 and not replay_saved:
		replay_saved=true
		send_command({"action":"save"})
		send_command({"action":"load"})
	for command in replay_driver.decide(snapshot):send_command(command)
	send_command({"action":"replay_step"})
func update_view_origin():
	var size:Array=snapshot.get("arena_size",[30,18])
	var next_origin=Vector2i.ZERO
	if int(size[0])>30 or int(size[1])>18:
		for person in snapshot.get("people",[]):
			if person["id"]==snapshot.get("actor"):
				var p:Array=person["tile"]
				next_origin=Vector2i(clampi(int(p[0])-15,0,int(size[0])-30),clampi(int(p[1])-9,0,int(size[1])-18))
				break
	if next_origin!=view_origin:
		var shift=Vector2(view_origin-next_origin)*CELL
		for id in drawn:drawn[id]=Vector2(drawn[id])+shift
		view_origin=next_origin
		terrain_layer.queue_redraw()

func tile(p) -> Vector2:
	return ORIGIN+(Vector2(float(p[0]),float(p[1]))-Vector2(view_origin))*CELL+Vector2(CELL/2,CELL/2)

func in_view(p:Vector2)->bool:
	return Rect2(ORIGIN,Vector2(720,432)).has_point(p)

func text_at(p:Vector2,value:String,size:int=18,col:Color=Color("#eee5d5")):
	draw_string(font,p,value,HORIZONTAL_ALIGNMENT_LEFT,-1,size,col)

func ritual_fraction(ch:Dictionary, tick:float)->float:
	return clampf((tick-float(ch.get("start",tick)))/maxf(1.0,float(ch["due"])-float(ch.get("start",tick))),0,1)

func ritual_segment(a:Vector2,b:Vector2,col:Color,width:float,world:bool):
	if not world:
		draw_line(a,b,col,width,true)
		return
	var n:int=maxi(1,ceili(a.distance_to(b)/10.0))
	for i in range(n):
		var p:Vector2=a.lerp(b,float(i)/n)
		var q:Vector2=a.lerp(b,float(i+1)/n)
		if in_view(p) and in_view(q):draw_line(p,q,col,width,true)

func ritual_arc(p:Vector2,r:float,progress:float,col:Color,width:float,world:bool,start:float=-PI/2):
	if progress<=0:return
	var count:int=maxi(1,ceili(80*progress))
	for i in range(count):
		var a:Vector2=p+Vector2.from_angle(start+TAU*progress*float(i)/count)*r
		var b:Vector2=p+Vector2.from_angle(start+TAU*progress*float(i+1)/count)*r
		ritual_segment(a,b,col,width,world)

# Presentation-only layered ritual geometry, clipped to the active battlefield.
var ritual_quality:int=2
var last_challenge_guard:float=-100.0
var raid_drawn:Dictionary={}
var raid_scene_key:String=""

func ritual_fx_line(a:Vector2,b:Vector2,clip:Rect2,col:Color,width:float):
	if not clip.has_point(a) or not clip.has_point(b):return
	if ritual_quality>0:draw_line(a,b,Color(col,.07*col.a),width*5,true)
	if ritual_quality>1:draw_line(a,b,Color(col,.15*col.a),width*2.5,true)
	draw_line(a,b,col,width,true)

func ritual_fx_arc(p:Vector2,radius:float,start:float,amount:float,clip:Rect2,col:Color,width:float):
	if amount<=0:return
	var count:int=maxi(1,ceili((48 if ritual_quality>0 else 24)*amount))
	for i in range(count):
		var a:Vector2=p+Vector2.from_angle(start+TAU*amount*float(i)/count)*radius
		var b:Vector2=p+Vector2.from_angle(start+TAU*amount*float(i+1)/count)*radius
		ritual_fx_line(a,b,clip,col,width)

func ritual_fx(r:Dictionary,center:Vector2,scale:float,clip:Rect2):
	var nodes:Array=r.get("nodes",[])
	if nodes.is_empty():return
	var tick:float=float(snapshot.get("tick",0))
	var phase:float=tick*.065
	var paused:bool=bool(r.get("paused",false))
	var active:bool=not paused and not r.get("finished",false) and r.get("group")!=null
	if active and not snapshot.get("observer_paused",false):phase+=minf(1.0,(clock-last_snapshot_at)*10.0)*.065
	var progress:float=clampf(float(r.get("work",0))/maxf(1.0,float(r.get("work_max",2000))),0,1)
	if r.get("mode")!="endurance":
		var group=r.get("group")
		if group!=null:progress=clampf((tick-float(group["anchors_due"]))/maxf(1.0,float(group["due"])-float(group["anchors_due"])),0,1)
	var radius:float=float(r.get("radius",15))*scale
	var violet=Color("#b89aff")
	var white=Color("#fff2e5")
	var gold=Color("#e9cc91")
	var light:float=.35 if paused else .95
	for i in range(nodes.size()):
		var p:Vector2=center+Vector2(float(nodes[i][0]-r["center"][0]),float(nodes[i][1]-r["center"][1]))*scale
		var amount:float=1.0 if i in r.get("completed",[]) else 0.0
		if i<r.get("node_work",[]).size():amount=clampf(float(r["node_work"][i])/100.0,0,1)
		for ch in r.get("channels",[]):
			if int(ch["slot"])==i and r.get("mode")!="endurance":amount=ritual_fraction(ch,tick)
		if amount<=0:continue
		var nr:float=maxf(6.0,scale*1.05)
		ritual_fx_arc(p,nr,phase,amount,clip,Color(gold,light),1.2)
		ritual_fx_arc(p,nr*1.28,-phase*.65,amount,clip,Color(violet,light),1.2)
		if progress>0:
			var end:Vector2=p.lerp(center,progress)
			ritual_fx_line(p,end,clip,Color(violet,.55*light),1.4)
			if active and ritual_quality>0:
				for j in range(3):
					var u:float=fposmod(phase*.35+float(j)/3.0+float(i)*.07,1.0)*progress
					var particle:Vector2=p.lerp(center,u)
					if clip.has_point(particle):
						draw_circle(particle,3.3,Color(violet,.14))
						draw_circle(particle,1.5,Color(white,.95))
	# Ring and sigil visibility are tied to actual accumulated work.
	for j in range(4):
		var f:float=clampf(progress*1.65-float(j)*.17,0,1)
		var rr:float=radius*(.85-float(j)*.155)
		var rot:float=phase*(.25+float(j)*.10)*(1 if j%2==0 else -1)
		ritual_fx_arc(center,rr,rot,f,clip,Color(gold if j%2==0 else violet,.85*light),1.5)
		for n in range(24 if ritual_quality>0 else 12):
			if float(n)/(24.0 if ritual_quality>0 else 12.0)>f:break
			var angle:float=rot+TAU*float(n)/(24.0 if ritual_quality>0 else 12.0)
			var a:Vector2=center+Vector2.from_angle(angle)*rr
			var b:Vector2=center+Vector2.from_angle(angle)*(rr-4)
			ritual_fx_line(a,b,clip,Color(gold,.65*light),1.0)
	var focus=r.get("focus")
	if focus!=null:
		var p:Vector2=center+Vector2(float(focus[0]-r["center"][0]),float(focus[1]-r["center"][1]))*scale
		for j in range(3):
			ritual_fx_arc(p,scale*(7.0-float(j)*1.5),-phase*float(j+1),1.0,clip,Color(white,.75),2.0)
		for i in range(12):
			var q:Vector2=center+Vector2.from_angle(TAU*float(i)/12.0)*radius
			ritual_fx_line(q,q.lerp(p,.85),clip,Color(violet,.55),1.4)
	var release=r.get("release_center")
	var started:float=float(r.get("release_start",-1))
	if release!=null and started>=0 and tick-started<30:
		var age:float=clampf((tick-started+minf(1.0,maxf(0.0,(clock-last_snapshot_at)*10.0)))/30.0,0,1)
		var p:Vector2=center+Vector2(float(release[0]-r["center"][0]),float(release[1]-r["center"][1]))*scale
		for j in range(4):
			var rr:float=maxf(2.0,scale*(age*7.0-float(j)*.65))
			ritual_fx_arc(p,rr,phase,1.0,clip,Color(white,(1-age)*.9),2.0)
		if clip.has_point(p):
			for j in range(4):
				draw_circle(p,maxf(2.0,scale*(2.0-float(j)*.35)*(1-age)),Color(violet,.10*(1-age)))
			draw_circle(p,maxf(1.0,scale*.65*(1-age)),Color(white,.95*(1-age)))
		if ritual_quality>0:
			for j in range(48 if ritual_quality>1 else 16):
				var angle:float=float(j)*2.399963
				var q:Vector2=p+Vector2.from_angle(angle)*scale*(1.0+age*6.0)*(.45+float(j%7)/12.0)
				if clip.has_point(q):draw_circle(q,maxf(.5,2.5*(1-age)),Color(gold,1-age))
		# Only actual released cells are hit indicators; expanding rings are decorative.

func ritual_draw(r:Dictionary,center:Vector2,scale:float,world:bool):
	var nodes:Array=r.get("nodes",[])
	if nodes.is_empty():return
	var tick:float=float(snapshot.get("tick",0))+(0.0 if snapshot.get("observer_paused",false) else minf(1.0,(clock-last_snapshot_at)*10.0))
	var fractions:Array=[]
	var core:float=1.0 if r.get("finished",false) else 0.0
	var group=r.get("group")
	if group!=null:core=clampf((tick-float(group["anchors_due"]))/maxf(1.0,float(group["due"])-float(group["anchors_due"])),0,1)
	if r.get("mode")=="endurance":core=clampf(float(r.get("work",0))/2000.0,0,1)
	for i in range(nodes.size()):
		var amount:float=1.0 if i in r.get("completed",[]) else 0.0
		if r.get("mode")=="endurance" and i<r.get("node_work",[]).size():amount=clampf(float(r["node_work"][i])/100.0,0,1)
		for ch in r.get("channels",[]):
			if int(ch["slot"])==i and ch.get("phase","")!="core" and r.get("mode")!="endurance":amount=ritual_fraction(ch,tick)
			if int(ch["slot"])==12:core=ritual_fraction(ch,tick)
		fractions.append(amount)
	var pale=Color("#a2a4d449")
	var glow=Color("#bba4ff")
	var light=Color("#e9d9ff")
	var radius:float=float(r.get("radius",15))*scale
	for i in range(nodes.size()):
		var point:Vector2=center+Vector2(float(nodes[i][0]-r["center"][0]),float(nodes[i][1]-r["center"][1]))*scale
		var next:Vector2=center+Vector2(float(nodes[(i+1)%nodes.size()][0]-r["center"][0]),float(nodes[(i+1)%nodes.size()][1]-r["center"][1]))*scale
		var amount:float=fractions[i]
		var small:float=maxf(3.0,scale*.55)
		if not world or in_view(point):
			draw_arc(point,small,0,TAU,20,pale,1,true)
			if amount>0:
				draw_circle(point,small*amount,Color(glow,.10+.14*amount))
				ritual_arc(point,small,amount,light,1.6,world)
				ritual_arc(point,small*.72,maxf(0.0,(amount-.2)/.8),glow,1.1,world,PI/2)
				for j in range(3):
					var step:float=clampf(amount*3.0-j,0,1)
					var a:Vector2=point+Vector2.from_angle(-PI/2+j*TAU/3)*small*.57
					var b:Vector2=point+Vector2.from_angle(-PI/2+(j+1)*TAU/3)*small*.57
					ritual_segment(a,a.lerp(b,step),light,1.3,world)
		# Outer circuit grows from the exact occupied/charged node, not a pre-lit polygon.
		var edge:float=minf(amount,float(fractions[(i+1)%nodes.size()]))
		ritual_segment(point,point.lerp(next,edge),glow,1.8,world)
		ritual_arc(center,radius*.93,amount/12.0,Color(glow,.70),1.2,world,-PI/2+i*TAU/12)
		if core>0:ritual_segment(point,point.lerp(center,core),Color(light,.48),1.4,world)
	ritual_arc(center,radius*.70,core,glow,2.0,world)
	ritual_arc(center,radius*.43,clampf(core*1.4-.25,0,1),light,1.4,world)
	for i in range(6):
		var a:Vector2=center+Vector2.from_angle(-PI/2+i*TAU/6)*radius*.7
		var b:Vector2=center+Vector2.from_angle(-PI/2+(i+2)*TAU/6)*radius*.7
		var part:float=clampf(core*2.0-.4,0,1)
		ritual_segment(a,a.lerp(b,part),light,1.4,world)
	if core>0 and (not world or in_view(center)):
		draw_circle(center,maxf(2.0,scale*.65)*core,Color(light,.3+.5*core))
		ritual_arc(center,scale*1.35,core,light,2.2,world)
	if world or scale>=6.0:ritual_fx(r,center,scale,Rect2(ORIGIN,Vector2(720,432)) if world else Rect2(58,88,648,432))

func draw_ground():
	terrain_layer.draw_rect(Rect2(0,0,960,640),Color("#172126"))
	terrain_layer.draw_rect(Rect2(ORIGIN,Vector2(720,432)),Color("#35483e"))
	for y in range(18):
		for x in range(30):
			var p=ORIGIN+Vector2(x,y)*CELL
			var wx=x+view_origin.x
			var wy=y+view_origin.y
			var c=Color("#34443b") if (wx*7+wy*11)%5<2 else Color("#35453b")
			c=c.lightened(float((wx*11+wy*7)%7)*.008)
			terrain_layer.draw_rect(Rect2(p,Vector2(24,24)),c)
			if (wx*3+wy*17)%13==0:
				terrain_layer.draw_rect(Rect2(p+Vector2(14,16),Vector2(5,2)),Color("#52634a"))
			if (wx*13+wy*17)%23==0:
				terrain_layer.draw_rect(Rect2(p+Vector2(5,6),Vector2(3,6)),Color("#61745b"))
				terrain_layer.draw_rect(Rect2(p+Vector2(8,4),Vector2(3,4)),Color("#758767"))
	for p in snapshot.get("terrain",[]):
		if not in_view(tile(p)):continue
		terrain_layer.draw_rect(Rect2(tile(p)-Vector2(11,11),Vector2(22,22)),Color("#59463e"))
		terrain_layer.draw_rect(Rect2(tile(p)-Vector2(6,7),Vector2(12,5)),Color("#80675a"))

func bar(p:Vector2,width:float,value:float,cap:float,color:Color):
	draw_rect(Rect2(p,Vector2(width,9)),Color("#343c3e"))
	draw_rect(Rect2(p,Vector2(width*clampf(value/maxf(cap,1),0,1),9)),color)

func resource_meter(x:float,y:float,width:float,key:String,label:String,cap:float,col:Color):
	hud_draw_count+=1
	var current=float(snapshot.get(key,0))
	var fraction=clampf(current/maxf(cap,1),0,1)
	var changed=clock-float(resource_changed.get(key,-100))
	var lost=maxf(current,float(resource_loss.get(key,current)))
	var trail=lerpf(lost,current,clampf(changed/.65,0,1))
	var fill=col
	if fraction<=.25:fill=col.lightened(.13)
	draw_rect(Rect2(x,y,width,54),Color("#202d35"))
	draw_rect(Rect2(x,y,width,54),col.darkened(.5),false,1)
	text_at(Vector2(x+10,y+19),label+("  !" if fraction<=.25 else ""),18,fill)
	var number="%.0f / %.0f" % [current,cap]
	var size=font.get_string_size(number,HORIZONTAL_ALIGNMENT_LEFT,-1,20)
	text_at(Vector2(x+width-10-size.x,y+20),number,20)
	draw_rect(Rect2(x+10,y+29,width-20,15),Color("#10191e"))
	draw_rect(Rect2(x+10,y+29,(width-20)*clampf(trail/maxf(cap,1),0,1),15),col.lightened(.42))
	draw_rect(Rect2(x+10,y+29,(width-20)*fraction,15),fill)
	if changed<.25:draw_rect(Rect2(x,y,width,54),fill,false,2)
func player_resources(p:Vector2):
	var caps=[100.0,float(snapshot.get("max_stamina",100)),float(snapshot.get("max_mana",1))]
	# Compact player-only bars are secondary to enemy telegraphs; no floating numbers.
	for i in range(3):
		var ratio=clampf(float(snapshot.get(RESOURCE_KEYS[i],0))/maxf(1,caps[i]),0,1)
		var offset=14 if p.y+30<ORIGIN.y+432 else -50
		var base=Rect2(p+Vector2(-17,offset+i*5),Vector2(34,4))
		draw_rect(base,Color("#11191d"))
		draw_rect(Rect2(base.position,Vector2(34*ratio,4)),Color(RESOURCE_COLORS[i]))
func draw_combat_label(p:Vector2,message:String,col:Color,offset:float):
	var width=font.get_string_size(message,HORIZONTAL_ALIGNMENT_LEFT,-1,17).x
	var x=clampf(p.x-width/2,27,740-width)
	var y=clampf(p.y+offset,105,503)
	var rect=Rect2(x-4,y-18,width+8,23)
	for attempt in range(5):
		if not combat_label_boxes.any(func(r):return r.intersects(rect)):break
		rect.position.y-=24
	if rect.position.y<87 or combat_label_boxes.any(func(r):return r.intersects(rect)):return
	combat_label_boxes.append(rect);y=rect.position.y+18
	draw_rect(rect,Color("#132129dd"))
	text_at(Vector2(x,y),message,17,col)
func endurance_point(p:Array)->Vector2:
	var field:Array=snapshot.get("endurance",{}).get("field",[0,0,96,64])
	return Vector2(58,88)+Vector2(float(p[0]-field[0])+.5,float(p[1]-field[1])+.5)*6.75

func draw_endurance():
	var data:Dictionary=snapshot["endurance"]
	var raid_data:Dictionary=snapshot["twenty"]
	var ritual:Dictionary=snapshot["raid_ritual"]
	var rect=Rect2(58,88,648,432)
	draw_rect(rect,Color("#35483e"))
	for x in range(0,97,8):
		draw_line(Vector2(58+x*6.75,88),Vector2(58+x*6.75,520),Color("#83968933"),1)
	for y in range(0,65,8):
		draw_line(Vector2(58,88+y*6.75),Vector2(706,88+y*6.75),Color("#83968933"),1)
	for cell in snapshot.get("terrain",[]):
		if rect.has_point(endurance_point(cell)):draw_rect(Rect2(endurance_point(cell)-Vector2(3.375,3.375),Vector2(6.75,6.75)),Color("#9b9d90"))
	for shelter in data.get("shelters",[]):
		var p:Vector2=endurance_point(shelter)
		var poly=PackedVector2Array([p+Vector2(0,-27),p+Vector2(27,0),p+Vector2(0,27),p+Vector2(-27,0)])
		draw_colored_polygon(poly,Color("#669e8b44"))
		draw_polyline(PackedVector2Array([poly[0],poly[1],poly[2],poly[3],poly[0]]),Color("#b4dbb0"),1.5,true)
		text_at(p+Vector2(-17,-30),"掩體",12,Color("#c5e7bf"))
	var cast_data=raid_data.get("cast")
	if cast_data!=null:
		for cell in cast_data.get("cells",[]):
			draw_rect(Rect2(endurance_point(cell)-Vector2(3.375,3.375),Vector2(6.75,6.75)),Color("#de5a554b"))
		var p:Vector2=endurance_point(cast_data["center"])
		draw_arc(p,11,0,TAU,24,Color("#ffb09b"),2,true)
		var remain:float=maxf(0,(float(cast_data["due"])-float(snapshot["tick"]))/10.0)
		text_at(Vector2(728,287),str(cast_data["label"]),15,Color("#ffb09b"))
		text_at(Vector2(728,308),"命中 %.1f 秒後" % remain,14,Color("#ffb09b"))
	ritual_draw(ritual,endurance_point(ritual["center"]),6.75,false)
	if ritual.get("focus")!=null:
		draw_arc(endurance_point(ritual["focus"]),47.25,0,TAU,64,Color("#e6bbff"),2,true)
	for cell in ritual.get("released_cells",[]):
		draw_rect(Rect2(endurance_point(cell)-Vector2(3.375,3.375),Vector2(6.75,6.75)),Color("#e3b2ff77"))
	if snapshot.has("apex"):
		draw_apex_fx(rect)
		draw_finisher_fx(rect)
	for cid in snapshot.get("corpses",{}):
		var p:Vector2=endurance_point(snapshot["corpses"][cid])
		draw_line(p-Vector2(3,3),p+Vector2(3,3),Color("#9b8a88"),1.5)
		draw_line(p+Vector2(-3,3),p+Vector2(3,-3),Color("#9b8a88"),1.5)
	var shield_rows:Dictionary=data.get("shields",{})
	for person in snapshot.get("people",[]):
		var cid:String=str(person["id"])
		var p:Vector2=raid_drawn.get(cid,endurance_point(person["tile"]))
		if not rect.has_point(p):continue
		var is_boss:bool=cid=="beast1"
		var color=Color("#d6a0f0") if cid in ritual["participants"] else Color("#acd9ee") if shield_rows.has(cid) else Color("#f1ce91")
		if person.get("hostile",false):color=Color("#eb9b83")
		var size:float=12.0 if is_boss else 4.5
		draw_circle(p,size,Color("#10191e"))
		draw_circle(p,size-1,color)
		if cid==data.get("manual_actor"):
			draw_arc(p,size+5,0,TAU,24,Color("#ffe5a1"),2.0,true)
		if is_boss:draw_arc(p,16,0,TAU,32,Color("#f3b2c1"),2,true)
		if shield_rows.has(cid):
			var sh:Dictionary=shield_rows[cid]
			var face:Vector2=Vector2(sh["facing"][0],sh["facing"][1])
			if float(sh["until"])>float(snapshot["tick"]) and float(sh["durability"])>0:
				draw_line(p+face*6+Vector2(-face.y,face.x)*5,p+face*6-Vector2(-face.y,face.x)*5,Color("#d5edfa"),3,true)
		bar(p+Vector2(-5,-8),10,float(person["hp"]),float(person["max_hp"]),color)
		demo_drawn_actors+=1
	draw_rect(rect,Color("#9dbaa0"),false,1)
	draw_rect(Rect2(718,88,224,432),Color("#1b2831"))
	text_at(Vector2(730,114),"世界討伐 "+str(data.get("roster","")) if data.get("world_raid") else "全戰場觀察 96×64",18,Color("#efd39b"))
	var seconds:int=int(data["seconds"])
	text_at(Vector2(730,141),"%02d:%02d ｜存活 %d/20" % [seconds/60,seconds%60,raid_data["alive"]],17)
	text_at(Vector2(730,169),str(raid_data["phase_name"]),18,Color("#e6b0ef"))
	bar(Vector2(730,179),200,float(raid_data["boss_hp"]),float(raid_data["boss_max"]),Color("#c36983"))
	text_at(Vector2(730,204),"%d / %d HP" % [raid_data["boss_hp"],raid_data["boss_max"]],15)
	text_at(Vector2(730,232),"核心鍊成 %d%%" % roundi(100*float(data["work"])/float(data["work_max"])),16,Color("#e2c8ff"))
	bar(Vector2(730,241),200,float(data["work"]),float(data["work_max"]),Color("#b69be8"))
	text_at(Vector2(730,264),"暫停・進度保留" if data["paused"] else "同步鍊成｜脈衝 %d/3" % data["pulses"],15,Color("#e2c8ff"))
	text_at(Vector2(730,337),"全域天災 %d/3" % data["global_casts"],16,Color("#f5a6a0"))
	text_at(Vector2(730,365),"重盾掩護 %d 次" % data["events"].get("shield_intercept",0),15,Color("#acd9ee"))
	text_at(Vector2(730,389),"續唱 %d 次" % data["events"].get("ritual_resumes",0),15,Color("#d6a0f0"))
	text_at(Vector2(730,415),"盾牌耐久",15,Color("#acd9ee"))
	var j:int=0
	for cid in shield_rows:
		var sh:Dictionary=shield_rows[cid]
		bar(Vector2(730+(j%2)*100,430+floori(j/2.0)*19),90,float(sh["durability"]),float(sh["max"]),Color("#acd9ee"))
		j+=1
	text_at(Vector2(730,503),"剩餘醫療包 %d" % data["supplies"],14)
	draw_rect(Rect2(24,534,918,84),Color("#18232b"))
	text_at(Vector2(34,557),"手動隊員：WASD 移動・J/K 攻擊・L 重盾・Space 閃避" if data.get("manual_actor")!=null else "紫：術士　藍：重盾騎士　金：其他隊員　紅：魔獸",16)
	text_at(Vector2(34,581),"F12 接管／交還 AI ｜ F6 特效品質 "+str(ritual_quality+1)+" ｜ F5 返回",16)
	if data.get("world_raid"):
		var maprect=Rect2(786,532,100,80)
		draw_rect(maprect,Color("#31443a"))
		for cell in snapshot.get("terrain",[]):
			var q=maprect.position+Vector2(float(cell[0])/2500.0,float(cell[1])/2000.0)*maprect.size
			draw_circle(q,0.65,Color("#758678"))
		var field:Array=data["field"]
		draw_rect(Rect2(maprect.position+Vector2(float(field[0])/2500.0,float(field[1])/2000.0)*maprect.size,Vector2(float(field[2])/2500.0,float(field[3])/2000.0)*maprect.size),Color("#e6bd83"),false,1.5)
		for person in snapshot.get("people",[]):
			var pos:Array=person["tile"]
			draw_circle(maprect.position+Vector2(float(pos[0])/2500.0,float(pos[1])/2000.0)*maprect.size,1.4,Color("#ef9e93") if person.get("hostile") else Color("#b9dcf0"))
		text_at(Vector2(890,553),"全世界",11,Color("#efd39b"))
		text_at(Vector2(890,568),"2500",11)
		text_at(Vector2(890,582),"×2000",11)
	text_at(Vector2(34,605),str(snapshot.get("observer_note","")),15,Color("#efd39b"))
	if snapshot.has("challenge"):draw_challenge()
	if snapshot.has("apex"):draw_apex_hud()

func draw_apex_fx(rect:Rect2):
	var a:Dictionary=snapshot["apex"]
	var tick:float=float(snapshot["tick"])+minf(1.0,maxf(0.0,(clock-last_snapshot_at)*10.0))
	var colors:Dictionary={"flame":Color("#ff863c"),"frost":Color("#80e5ff"),"thunder":Color("#e9caff"),"starcore":Color("#ffda92")}
	for row in a.get("scorch",[]):
		var p:Vector2=endurance_point(row["tile"])
		if not rect.has_point(p):continue
		var age:float=clampf((float(row["until"])-tick)/55.0,0,1)
		draw_rect(Rect2(p-Vector2(3.3,3.3),Vector2(6.6,6.6)),Color(0.65,0.12,0.03,.4*age))
		draw_line(p+Vector2(-2,2),p+Vector2(sin(tick*.8+p.x)*2,-4),Color(1,.47,.08,.75*age),1.5,true)
	var z=a.get("cast")
	if z!=null:
		var p:Vector2=endurance_point(z["origin"])
		var col:Color=colors.get(z["kind"],Color.WHITE)
		var u:float=clampf((tick-float(z["start"]))/maxf(1.0,float(z["due"])-float(z["start"])),0,1)
		for cell in z["cells"]:
			var q:Vector2=endurance_point(cell)
			if rect.has_point(q):draw_rect(Rect2(q-Vector2(3.2,3.2),Vector2(6.4,6.4)),Color(col,.15))
		if z["kind"]=="starcore":
			for j in range(3):
				var center:Vector2=p-Vector2(0,float(j)*22*u)
				ritual_fx_arc(center,25+float(j)*9,tick*.04*(1 if j%2==0 else -1),u,rect,Color(col,.85),2)
			var orb:Vector2=p-Vector2(0,70*u)
			if rect.has_point(orb):
				for j in range(5):
					draw_circle(orb,maxf(1.0,(22.0-float(j)*4)*u),Color(.65+float(j)*.07,.36+float(j)*.12,1,.17))
				draw_circle(orb,maxf(1.0,8*u),Color.WHITE)
				for j in range(12):
					var angle:float=tick*.14+TAU*j/12.0
					var q:Vector2=orb+Vector2.from_angle(angle)*(32-21*u)
					ritual_fx_line(q,orb,rect,Color.from_hsv(float(j)/12.0,.7,1,.7),1.5)
		else:ritual_fx_arc(p,14,tick*.05,u,rect,col,2)
	for row in a.get("effects",[]):
		var age:float=clampf((tick-float(row["tick"]))/30.0,0,1)
		var origin:Vector2=endurance_point(row["origin"])
		var target:Vector2=endurance_point(row["target"])
		var col:Color=colors.get(row["kind"],Color.WHITE)
		if row["kind"]=="starcore" and a.get("finisher")!=null:
			var orb:Vector2=target-Vector2(0,90.0*(1.0-minf(1.0,age*4.0)))
			if age<.25:
				draw_circle(orb,12.0*(1.0-age),Color("#eab3ff"))
				draw_circle(orb,5.0,Color("#fff0b6"))
			else:
				for j in range(4):ritual_fx_arc(target,maxf(3.0,age*70.0-j*6.0),0,1.0,rect,Color(col,1.0-age),3)
		elif row["kind"] in ["flame","starcore"]:
			ritual_fx_line(origin,target,rect,Color(col,(1-age)*.8),9 if row["kind"]=="starcore" else 3)
			ritual_fx_line(origin,target,rect,Color(1,.95,.8,(1-age)*.85),3)
		elif row["kind"]=="thunder":
			for j in range(3):
				var points:PackedVector2Array=PackedVector2Array()
				for i in range(7):
					var q:Vector2=target+Vector2(sin(float(i)*3.7+float(j)*7)*12,-float(6-i)*16)
					points.append(q)
				draw_polyline(points,Color(col,(1-age)*.9),3,true)
		elif row["kind"]=="frost":
			for i in range(8):
				var q:Vector2=target+Vector2.from_angle(i*TAU/8)*18*age
				ritual_fx_line(target,q,rect,Color(col,1-age),3)
		for j in range(3):ritual_fx_arc(target,maxf(2.0,age*45-j*6),0,1.0,rect,Color(col,(1-age)*.7),2)

func draw_finisher_fx(rect:Rect2):
	var f=snapshot.get("apex",{}).get("finisher")
	if f==null:return
	var wave=f.get("wave")
	if wave!=null:
		var p:Vector2=endurance_point(wave["origin"])
		var facing:Vector2=Vector2(wave["facing"][0],wave["facing"][1])
		var angle:float=facing.angle()
		var progress:float=clampf(float(snapshot["tick"]-wave["start"])/5.0,0,1)
		var pos:Vector2=p+facing*float(wave["step"])*7.3
		ritual_fx_arc(pos,14.0+float(wave["step"])*1.3,angle-1.0+progress*.7,.32,rect,Color("#88dcff"),3)
		for cell in wave.get("cells",[]):
			var q:Vector2=endurance_point(cell)
			if rect.has_point(q):draw_circle(q,2,Color("#d0edff"))
	var decoy=f.get("decoy")
	if decoy!=null:
		var p:Vector2=endurance_point(decoy["tile"])
		if rect.has_point(p):
			draw_circle(p,6,Color("#8da2d260"))
			draw_arc(p,8,0,TAU,24,Color("#a0d3ed"),1,true)
	var ward=f.get("ward")
	if ward!=null:
		var p:Vector2=endurance_point(ward["origin"])
		var v:Vector2=Vector2(ward["facing"][0],ward["facing"][1])
		for j in range(3):
			ritual_fx_arc(p+v*4,12+j*4,v.angle()-1.4,.45,rect,Color("#81d8fa"),2)
	var pounce=f.get("pounce")
	if pounce!=null:
		for cell in pounce["path"]:
			var p:Vector2=endurance_point(cell)
			if rect.has_point(p):draw_rect(Rect2(p-Vector2(3,3),Vector2(6,6)),Color("#ff704d55"))
	for ev in f.get("events",[]):
		var age:float=float(snapshot["tick"]-ev["tick"])/10.0
		if age<0 or age>0.8 or ev["kind"] not in ["deflect","crescent_hit","terrain"]:continue
		var pos:Vector2=endurance_point(ev.get("target",ev["origin"]) if ev["kind"]=="deflect" else ev["origin"])
		for j in range(15):
			var a:float=j*2.399
			var q:Vector2=pos+Vector2.from_angle(a)*age*32.0
			ritual_fx_line(q,q+Vector2.from_angle(a)*5.0,rect,Color(1,.66,.24,1.0-age),1.5)

func draw_apex_hud():
	var a:Dictionary=snapshot["apex"]
	draw_rect(Rect2(24,530,744,91),Color("#14202b"))
	text_at(Vector2(34,551),"破界者｜巔峰能力試玩　HP %d/%d　MP %d" % [a["hp"],a["max_hp"],a["mana"]],17,Color("#ffdd97"))
	text_at(Vector2(34,576),"1 弧光斬｜2 殘影｜3 六紋反界｜4 星核｜F8 瞬步" if a.get("finisher")!=null else "1 炎刃｜2 霜晶｜3 雷鳴｜4 破界星核｜F8 瞬步",17)
	text_at(Vector2(34,600),"WASD 移動・J/K 斬擊・L 格擋・Space 閃避・F5 返回",15)
	if a.get("cast")!=null:text_at(Vector2(730,287),str(a["cast"]["name"])+" 凝聚中",16,Color("#ffd2a0"))
	if a["status"]=="ended":text_at(Vector2(275,72),"試玩結束｜F5 返回",19,Color("#ffe5b1"))
func draw_challenge():
	var ch:Dictionary=snapshot["challenge"]
	var state:String=str(ch["status"])
	var q=ch.get("target_tile")
	if q!=null:
		var p:Vector2=endurance_point(q)
		draw_arc(p,14,0,TAU,32,Color("#ffe1a0"),2,true)
		text_at(p+Vector2(-20,-20),"守護目標",12,Color("#ffe1a0"))
	draw_rect(Rect2(24,534,744,84),Color("#17232f"))
	text_at(Vector2(34,557),"守住十二道術式｜剩餘 %.1f 秒｜親自掩護 %d 次" % [float(ch["remaining"])/10.0,ch["manual_blocks"]],17,Color("#ffe1a0"))
	text_at(Vector2(34,581),"面向古龍，按住 L 架盾｜WASD 移動｜Space 閃避｜F5 返回",15)
	text_at(Vector2(34,605),"目標：實際重盾掩護至少一次＋儀式命中｜錨點 %d/12" % ch["active_nodes"],15,Color("#cfb7ff"))
	if state in ["ready","gold","clear","retry"]:
		draw_rect(Rect2(118,208,528,144),Color("#111927ef"))
		draw_rect(Rect2(118,208,528,144),Color("#e8ca92"),false,2)
		var label:String="你能守住這道魔法嗎？" if state=="ready" else "守護成功！" if state=="gold" else "術式命中・尚未完成守護目標" if state=="clear" else "挑戰結束・再試一次"
		text_at(Vector2(140,247),label,24,Color("#ffe1a0"))
		text_at(Vector2(140,286),"按住 L 開始；站在古龍和金圈術士之間。" if state=="ready" else "實際儀式傷害 %d ｜ 掩護 %d 次" % [ch["damage"],ch["manual_blocks"]],17)
		text_at(Vector2(140,322),"F5 回到選單，選擇挑戰重新開始。",15)

func _draw():
	combat_label_boxes.clear()
	demo_drawn_actors=0;demo_draw_tick=int(snapshot.get("tick",-1))
	draw_rect(Rect2(0,0,960,76),Color("#101c25"))
	draw_line(Vector2(24,72),Vector2(942,72),Color("#c5a775"),1)
	text_at(Vector2(24,30),"CLAUSUS  /  戰鬥實驗場",24,Color("#efd39b"))
	text_at(Vector2(24,58),status_line,17)
	if snapshot.is_empty() or snapshot.get("lobby",false):return
	if snapshot.has("endurance"):
		draw_endurance();return
	if not snapshot.get("started",false):
		text_at(Vector2(24,79),"尚未開始｜按 Enter 或任一有效操作開始",17,Color("#f4d69d"))
	if snapshot.get("chapter",false):draw_chapter_scene()
	var terrain_data:Dictionary=snapshot.get("terrain_view",{})
	if not terrain_data.is_empty():
		for cell in terrain_data.get("cells",[]):
			var center=tile(cell)
			if not in_view(center):continue
			var z=float(cell[2])
			var color=Color(0.76,0.68,0.42,clampf(z/28.0,0.0,0.62))
			if cell[3]=="mud":color=Color("#825c3566")
			if cell[3]=="shallow_water":color=Color("#398bc966")
			if cell[3] in ["fallen_tree","rubble"]:color=Color("#886c5266")
			if cell[3]=="scorched":color=Color("#b3492788")
			# Translucent height bands + contour marks, not new collision geometry.
			draw_rect(Rect2(center-Vector2(12,12),Vector2(24,24)),color)
			if cell[3]=="hill" and int(z)%4==0:
				draw_line(center+Vector2(-10,9),center+Vector2(10,9),Color("#d4c68a55"),1)
			if cell[3]=="shallow_water":draw_line(center+Vector2(-8,-4),center+Vector2(8,-4),Color("#98d4ed66"),1.5)
			if cell[3]=="mud":draw_circle(center+Vector2(5,5),3,Color("#60453499"))
		for obj in terrain_data.get("objects",[]):
			var center=tile(obj["tile"])
			if not in_view(center):continue
			if obj["kind"]=="tree":
				draw_rect(Rect2(center+Vector2(-3,-6),Vector2(6,16)),Color("#775437"))
				draw_circle(center+Vector2(0,-10),10,Color("#284a37"));draw_circle(center+Vector2(-3,-13),7,Color("#48674a"))
			else:
				draw_colored_polygon(PackedVector2Array([center+Vector2(-10,7),center+Vector2(-8,-4),center+Vector2(0,-10),center+Vector2(9,-4),center+Vector2(11,8)]),Color("#7d8582"))
		for cell in terrain_data.get("cells",[]):
			var key=Vector2i(int(cell[0]),int(cell[1]))
			var alpha:float=float(fog_alpha.get(key,.46 if [cell[0],cell[1]] in terrain_data.get("fog",[]) else 0.0))
			if alpha>.005 and in_view(tile(cell)):draw_rect(Rect2(tile(cell)-Vector2(12,12),Vector2(24,24)),Color(.07,.11,.15,alpha))
		text_at(Vector2(515,78),"高度 "+str(terrain_data.get("height",0))+" m",16,Color("#a8d18f"))
	for field in snapshot.get("physical_fields",[]):
		var p=tile(field["tile"])
		if not in_view(p):continue
		var heat=float(field["heat"])
		if heat>0:
			draw_circle(p,clampf(7/sqrt(float(field["volume"])),5,13),Color("#e7a15a66"))
			draw_circle(p,4,Color("#ffd28b"))
		if field["circle"]:draw_arc(p,10,0,TAU,24,Color("#bda8ed"),1.5)
		var flow=Vector2(field["flow"][0],field["flow"][1])
		if flow!=Vector2.ZERO:draw_line(p,p+flow*15,Color("#91d6df"),2)
		if field["shape"]=="arrow" and heat>0:draw_line(p-Vector2(6,0),p+Vector2(6,0),Color("#ffe0a3"),3)
	for field in snapshot.get("fusion_fields",[]):
		var center=tile(field["tile"])
		if not in_view(center):continue
		if field["kind"]=="mist":
			draw_rect(Rect2(center-Vector2(12,12),Vector2(24,24)),Color("#c6d5dc66"))
			draw_circle(center,9,Color("#dfe9ec40"))
		else:
			draw_rect(Rect2(center-Vector2(12,12),Vector2(24,24)),Color("#80c4e66b"))
			draw_line(center-Vector2(9,5),center+Vector2(8,7),Color("#c9edff"),1.5)
	for field in snapshot.get("typed_magic_fields",[]):
		var p=tile(field["tile"])
		if not in_view(p):continue
		draw_arc(p,9,0,TAU,16,Color("#b3a0d2"),1.5)
	var swing=snapshot.get("swing")
	if swing!=null:
		for p in swing.get("cells",[swing["tile"]]):
			if not in_view(tile(p)):continue
			draw_rect(Rect2(tile(p)-Vector2(11,11),Vector2(22,22)),Color("#c34b3b55"))
			draw_rect(Rect2(tile(p)-Vector2(11,11),Vector2(22,22)),Color("#f7a071"),false,1.5)
	var ritual:Dictionary=snapshot.get("raid_ritual",{})
	if not ritual.is_empty():
		ritual_draw(ritual,tile(ritual["center"]),CELL,true)
		if ritual.get("focus")!=null:
			var focus_point:Vector2=tile(ritual["focus"])
			ritual_arc(focus_point,7*CELL,1.0,Color("#dbb3ff"),2.2,true)
		for cell in ritual.get("released_cells",[]):
			if in_view(tile(cell)):draw_rect(Rect2(tile(cell)-Vector2(11,11),Vector2(22,22)),Color("#bb88ff55"))
	# Ground layer: cast circles and authoritative predicted attack cells before sprites.
	for preview in snapshot.get("attack_preview",[]):
		var is_player:bool=preview["actor"]==snapshot["actor"]
		var col=Color("#9ed8d7") if preview["kind"]=="magic" else Color("#f5d299")
		if not is_player:col=Color("#ff947d")
		for cell in preview["cells"]:
			if not in_view(tile(cell)):continue
			draw_rect(Rect2(tile(cell)-Vector2(11,11),Vector2(22,22)),Color(col,.17))
			draw_rect(Rect2(tile(cell)-Vector2(10,10),Vector2(20,20)),Color(col,.8),false,1.4)
	if snapshot.get("cast_visual")!=null:
		for cell in snapshot["cast_visual"].get("circle_cells",[]):
			var center=tile(cell)
			if in_view(center):draw_rect(Rect2(center-Vector2(15,15),Vector2(30,30)),Color("#bda2ee35"),true)
		for person in snapshot.get("people",[]):
			if person["id"]!=snapshot["actor"]:continue
			var p:Vector2=drawn.get(person["id"],tile(person["tile"]))
			var tick=float(snapshot["tick"])+(0.0 if snapshot.get("observer_paused",false) else minf(1,(clock-last_snapshot_at)*10))
			fx.ring(self,p+Vector2(0,9),snapshot["cast_visual"],tick,font)
			fx_ring_frames+=1
	for cid in snapshot.get("corpses",{}):
		var p:Vector2=tile(snapshot["corpses"][cid])
		if not in_view(p):continue
		var t=clampf((clock-float(death_at.get(cid,clock)))/.7,0,1)
		var pose=smoothstep(0,1,t)
		draw_set_transform(p+Vector2(0,pose*7),pose*PI/2,Vector2.ONE)
		draw_texture_rect(sprites["hero"] if cid==snapshot["actor"] else sprites["npc"],Rect2(-15,-15,30,30),false,Color.WHITE.lerp(Color("#797477"),pose))
		draw_set_transform(Vector2.ZERO)
		if t>=1:
			death_pose_done[cid]=true
			text_at(p+Vector2(-14,27),"倒下",15,Color("#b5a4a1"))
	for drop in snapshot.get("drops",[]):
		if not in_view(tile(drop["tile"])):continue
		draw_rect(Rect2(tile(drop["tile"])-Vector2(3,3),Vector2(6,6)),Color("#eed19b"))
	for person in snapshot.get("people",[]):
		var id=person["id"]
		var p:Vector2=drawn.get(id,tile(person["tile"]))
		if not in_view(p):continue
		var is_hero:bool=id==snapshot["actor"]
		var tex:Texture2D=sprites["beast"] if person.get("species")!=null else sprites["hero"] if is_hero else sprites["npc"]
		draw_rect(Rect2(p+Vector2(-10,8),Vector2(20,4)),Color("#26342c"))
		var hit_age=10.0
		for evt in snapshot.get("visual_events",[]):
			if evt.get("actor")==id and evt.get("kind")=="hit":hit_age=minf(hit_age,(float(snapshot["tick"])-float(evt["tick"]))*0.1)
		var impact=maxf(0,1-hit_age/.22)
		var face_vec=Vector2(person["facing"][0],person["facing"][1])
		var recoil=-face_vec*impact*3
		draw_texture_rect(tex,Rect2(p+recoil-Vector2(19,30),Vector2(38,38)),false,Color.WHITE.lerp(Color("#ffb6a3"),impact*.65))
		var phase=1.0
		if person.get("pending")!=null:phase=clampf(1-(float(person["pending"]["due"])-float(snapshot["tick"]))/8,0,1)
		fx.weapon(self,p+recoil,face_vec,str(person.get("weapon_kind","unarmed")),phase,Color("#efcb88") if is_hero else Color("#dd8b83"))
		demo_drawn_actors+=1
		var hostile:bool=person.get("hostile",false)
		if is_hero:
			draw_arc(p+Vector2(0,9),12,0,TAU,20,Color("#ffe09a"),2)
			player_resources(p)
			var face=Vector2.from_angle(display_facing)
			draw_line(p+face*10,p+face*20,Color("#fff0bc"),3)
			var quarters=int(snapshot.get("rotation",0))
			if quarters!=0:
				var sign_dir=1 if quarters>0 else -1
				draw_arc(p,25,display_facing-sign_dir*1.9,display_facing,18,Color("#f6cd82"),3,true)
				draw_line(p+face*13,p+face*27,Color("#fff0bc"),3,true)
		elif hostile or person["hp"]<person.get("max_hp",100):
			bar(p+Vector2(-12,-29),24,person["hp"],person.get("max_hp",100),Color("#df8978") if hostile else Color("#bfc98b"))
		if is_hero or hostile:
			text_at(p+Vector2(-12,-32),"你" if is_hero else str(person["name"]),16,Color("#f6dc9d") if is_hero else Color("#ffae9a"))
		elif not is_hero:
			text_at(p+Vector2(-15,-30),str(person["name"]),15,Color("#d8e0d7"))
		var pending=person.get("pending")
		if pending!=null and snapshot.get("chapter",false):
			var facing=Vector2(pending.get("facing",[1,0])[0],pending.get("facing",[1,0])[1])
			draw_line(p,p+facing*float(pending.get("reach",1))*CELL,Color("#f5db9f"),2)
		if person.get("guard"):draw_arc(p,15,0,TAU,24,Color("#a0ddeb"),2)
		var shield_hp:float=float(snapshot.get("twenty",{}).get("wards",{}).get(id,0))
		if shield_hp>0:draw_arc(p+Vector2(0,6),19,0,TAU,24,Color("#91cde999"),1.5,true)
		var beast_magic:Dictionary=person.get("beast_magic",{})
		var monster_cast=beast_magic.get("cast")
		if monster_cast!=null:
			var t:float=float(snapshot["tick"])+minf(1.0,(clock-last_snapshot_at)*10.0)
			var progress:float=ritual_fraction(monster_cast,t)
			ritual_arc(p+Vector2(0,6),24,progress,Color("#ffad75"),2.3,true)
			draw_combat_label(p,str(monster_cast["label"]),Color("#ffd29b"),-49)
		var state_y:float=34.0
		for state in beast_magic.get("states",[]):
			var state_colors={"rage":Color("#f07659"),"shell":Color("#d0ca97"),"slow":Color("#85c9fc"),"silence":Color("#bf9be9"),"venom":Color("#9ad173")}
			var state_color:Color=state_colors.get(state["id"],Color.WHITE)
			draw_arc(p+Vector2(0,7),17+state_y*.05,0,TAU,28,Color(state_color,.7),1.5,true)
			text_at(p+Vector2(-18,state_y),str(state["name"]),13,state_color);state_y+=14
		if is_hero and snapshot.get("cast_visual")==null and snapshot.get("cast")!=null:draw_arc(p+Vector2(0,9),19,clock*3,clock*3+4.6,20,Color("#ba9dec"),2)
	if snapshot.get("beast")!=null and snapshot.get("scenario")!="rival" and in_view(drawn.get("beast",tile(snapshot["beast"]))):
		var p:Vector2=drawn.get("beast",tile(snapshot["beast"]))
		var collapse=clampf((clock-float(death_at.get("beast",clock)))/.7,0,1) if snapshot["beast_hp"]<=0 else 0.0
		var species=str(snapshot.get("monster_choice","ridgeback"))
		var scale_factor=1.3 if species=="elder" else .82 if species=="stalker" else 1.0
		var skins={"elder":Color("#bcc7dc"),"stalker":Color("#99d0bf"),"ironhorn":Color("#e0b38b"),"sentinel":Color("#a0adc3"),"pursuer":Color("#c0d5a2"),"spell_hunter":Color("#c5a3ed")}
		var skin:Color=skins.get(species,Color.WHITE)
		draw_texture_rect(sprites["beast"],Rect2(p-Vector2(30,28-collapse*10)*scale_factor,Vector2(60,38-collapse*14)*scale_factor),false,skin.lerp(Color("#797477"),collapse))
		demo_drawn_actors+=1
		if snapshot.get("locked"):draw_arc(p,28,0,TAU,24,Color("#eacb81"),2)
		if snapshot["beast_hp"]>0:
			bar(p+Vector2(-22,-25),44,snapshot["beast_hp"],snapshot["beast_max"],Color("#db815f"))
			text_at(p+Vector2(-30,-32),str(snapshot.get("beast_name","棘脊獵獸")),16,Color("#f9c095"))
			if snapshot.get("beast_armor",0)>0:bar(p+Vector2(-22,-19),44,snapshot["beast_armor"],32,Color("#9eb5cc"))
			if snapshot.get("beast_open",false):text_at(p+Vector2(22,20),"破綻",15,Color("#ffe3a3"))
		if swing!=null:text_at(p+Vector2(-20,34),str(swing.get("kind","撲擊"))+"！",17,Color("#ffb077"))
		elif snapshot["beast_hp"]>0:
			draw_arc(p+Vector2(0,8),18,0,TAU,20,Color("#d28a6e"),1.5)
			if snapshot.get("target")==snapshot.get("actor"):text_at(p+Vector2(-23,35),"追擊你",17,Color("#ffb077"))
		# Result text is drawn after effects in a separate pass.
	for event in snapshot.get("visual_events",[]):
		if event.get("origin")==null or (not in_view(tile(event["origin"])) and event.get("kind")!="shadow_laser"):continue
		var age=(float(snapshot["tick"])-float(event["tick"]))*0.1
		if not snapshot.get("observer_paused",false):age+=minf(.1,clock-last_snapshot_at)
		if event["kind"]!="commit_beat" or age<.22:fx.event(self,event,tile(event["origin"]),age,CELL,Vector2(view_origin))
		var reward_labels={"perfect_guard":"完美格擋","block":"格擋","perfect_dodge":"極限閃避","backstab":"背襲","armor_break":"破甲","commit_fail":"戰技中斷","silent_cast":"無詠唱","area_cast":"區域魔法","defeat":"擊倒"}
		if reward_labels.has(event["kind"]) and age<.8 and not (event["kind"]=="commit_release" and snapshot.get("visual_events",[]).any(func(e):return e.get("kind")=="commit_hit" and e.get("actor")==event.get("actor") and e.get("tick",0)>=event.get("tick",0))):
			var col=Color("#7de6f5") if event["kind"] in ["perfect_guard","block","perfect_dodge"] else Color("#ffdb85")
			draw_combat_label(tile(event["origin"]),reward_labels[event["kind"]],col,-45-age*18)
	for zone in snapshot.get("support_zones",[]):
		var center=tile(zone["tile"])
		if in_view(center):draw_arc(center,float(zone["radius"])*CELL,0,TAU,32,Color("#ba9ce8"),2,true)
	for snare in snapshot.get("traps",[]):
		var p=tile(snare["tile"])
		if in_view(p):draw_arc(p,9,0,TAU,16,Color("#b7a1ed"),2,true)
	for arrow in snapshot.get("projectiles",[]):
		var p=tile(arrow["tile"])
		if not in_view(p):continue
		var face=Vector2(arrow["facing"][0],arrow["facing"][1])
		draw_line(p-face*13,p+face*7,Color("#f5d299"),2.5,true)
		draw_line(p+face*7,p+face*2+Vector2(-face.y,face.x)*3,Color("#f5d299"),1.5,true)
	# Upper text layer, separated from sprites and nameplates.
	for person in snapshot.get("people",[]):
		var message=str(person.get("flash",""))
		if message in ["","閃避","戰技成功","戰技失敗・硬直"]:continue
		var p:Vector2=drawn.get(person["id"],tile(person["tile"]))
		if in_view(p):draw_combat_label(p,message,Color("#ffd2a1"),-66)
	if snapshot.get("beast")!=null and str(snapshot.get("beast_flash",""))!="" and in_view(tile(snapshot["beast"])):
		draw_combat_label(drawn.get("beast",tile(snapshot["beast"])),str(snapshot["beast_flash"]),Color("#ffdcaa"),-84)
	# Side panel is secondary: action status, not vital resources.
	if snapshot.get("arena_size",[30,18])==[500,250]:
		text_at(Vector2(28,78),"大型場 500×250｜視窗 "+str(view_origin),16,Color("#a8d18f"))
	draw_rect(Rect2(752,86,190,432),Color("#1d2b30"))
	text_at(Vector2(764,114),"AI 觀察模式" if snapshot.get("observer","off")!="off" else "戰鬥狀態",21,Color("#efd39b"))
	var movement="移動中" if snapshot.get("move_intent",[0,0])!=[0,0] else "待命"
	text_at(Vector2(764,143),movement,18)
	text_at(Vector2(764,168),str(snapshot.get("stage","")).split("｜")[0],19)
	draw_line(Vector2(764,184),Vector2(930,184),Color("#465760"))
	text_at(Vector2(764,211),"下一個戰技",18,Color("#efd39b"))
	var labels={"hunt_strike":"普攻","hunt_heavy":"重擊","guard":"防禦","hunt_evade":"閃避","enchant":"附魔","ward":"防護屏障","disrupt":"干擾","ember":"火矢","frost":"霜縛","mend":"微光治癒","vigor":"回息","stride":"輕風步","focus":"凝神","quick_cut":"迅擊","thrust":"突刺","sweep":"橫掃","fire_source":"火源產生","gas_flow":"氣體流動","energy_transfer":"能量傳導","magic_circle":"魔法陣","amplify":"增幅","compress":"濃縮","reshape":"形變"}
	labels["sniper_shot"]="決勝射擊";labels["bow_shot"]="瞄準射擊";labels["bow_power"]="蓄力射擊";labels["bow_quick"]="迅射"
	if snapshot.get("build",{}).get("kit")=="bow":text_at(Vector2(764,197),"箭矢 "+str(snapshot.get("ammo",0)),16,Color("#f5d299"))
	var y=238
	if snapshot.get("queue",[]).is_empty():text_at(Vector2(764,y),"—",17,Color("#81969a"))
	for v in snapshot.get("queue",[]):
		text_at(Vector2(764,y),str(labels.get(v,v)),17);y+=24
	draw_line(Vector2(764,268),Vector2(930,268),Color("#465760"))
	text_at(Vector2(764,295),"詠唱",18,Color("#bca8ec"))
	y=322
	var casting=snapshot.get("cast")
	if casting!=null:
		text_at(Vector2(764,y),"融合術式進行中" if casting.has("fusion") else "雙輸出陣列" if casting.has("linked") else str(labels.get(casting["spell"],""))+" 進行中",16);y+=21
	for v in snapshot.get("magic_queue",[]):
		text_at(Vector2(764,y),str(labels.get(v,v)),16);y+=21
	if casting==null and snapshot.get("magic_queue",[]).is_empty():text_at(Vector2(764,y),"—",17,Color("#81969a"))
	if snapshot.get("perspective","")!="":
		text_at(Vector2(764,367),"個人感知（非全知）",16,Color("#a8d18f"))
		var own:Array=[]
		for person in snapshot.get("people",[]):
			if person["id"]==snapshot["actor"]:own=person["tile"]
		if own.size()==2:
			var radar=Vector2(847,422)
			draw_circle(radar,40,Color("#101c25"));draw_arc(radar,40,0,TAU,32,Color("#52676a"),1)
			if int(snapshot.get("vision_angle",360))==150:
				var f: Array=snapshot.get("vision_facing",[1,0])
				var angle=Vector2(f[0],f[1]).angle()
				var fan=PackedVector2Array([radar])
				for i in range(31):fan.append(radar+Vector2.from_angle(angle-deg_to_rad(75)+deg_to_rad(150)*i/30.0)*40)
				draw_colored_polygon(fan,Color("#b7e6b52a"))
				draw_arc(radar,40,angle-deg_to_rad(75),angle+deg_to_rad(75),32,Color("#b7e6b5"),2,true)
			draw_circle(radar,3,Color("#efcb88"))
			for person in snapshot.get("people",[]):
				if person["id"]==snapshot["actor"]:continue
				var offset=Vector2(person["tile"][0]-own[0],person["tile"][1]-own[1])/maxf(1,float(snapshot.get("vision_range",180)))*40
				if offset.length()<=40:draw_circle(radar+offset,3,Color("#ee857d"))
	if not ritual.is_empty():
		draw_rect(Rect2(754,347,186,169),Color("#1b2434"))
		text_at(Vector2(765,368),"同步大陣" if ritual.get("mode")=="chorus" else "逐點鍊成",16,Color("#e3cdfb"))
		ritual_draw(ritual,Vector2(847,437),56.25/float(ritual.get("radius",15)),false)
		text_at(Vector2(764,511),"%d / 12 節點" % ritual.get("completed",[]).size(),15,Color("#e3cdfb"))
	if snapshot.has("twenty"):
		var raid_data:Dictionary=snapshot["twenty"]
		draw_rect(Rect2(190,9,565,61),Color("#171c29"))
		text_at(Vector2(201,28),str(raid_data["name"])+" ｜ "+str(raid_data["phase_name"]),18,Color("#e8b6f1"))
		bar(Vector2(201,35),540,float(raid_data["boss_hp"]),float(raid_data["boss_max"]),Color("#c36983"))
		text_at(Vector2(201,59),"%d / %d HP ｜ 存活 %d/20 ｜ 撤離 %d" % [raid_data["boss_hp"],raid_data["boss_max"],raid_data["alive"],raid_data["escaped"]],15,Color("#f5d0cc"))
		if raid_data.get("cast")!=null:
			var cast_data:Dictionary=raid_data["cast"]
			text_at(Vector2(764,344),str(cast_data["label"]),16,Color("#ffad75"))
		if raid_data.get("exposed"):text_at(Vector2(764,197),"破甲窗口",16,Color("#d2b1fa"))
		if raid_data.get("prepared"):text_at(Vector2(764,540),"破界脈衝 %d/3" % raid_data.get("pulse_damage",[]).size(),16,Color("#e3cdfb"))
	var spin=absi(int(snapshot.get("rotation",0)))
	if spin>0:
		text_at(Vector2(764,399),"本次重擊 %d°" % (spin*90),17,Color("#ffc57c"))
		text_at(Vector2(764,424),"命中 ×%.2f" % (1+.1*spin),17)
		text_at(Vector2(764,449),"受傷 ×%.2f" % snapshot.get("rotation_risk",1),17)
	# Persistent bottom HUD: exact values and large, high-contrast bars.
	draw_rect(Rect2(24,526,918,110),Color("#18232b"))
	resource_meter(30,531,294,"hp","生命",snapshot.get("max_hp",100),Color(RESOURCE_COLORS[0]))
	resource_meter(333,531,294,"stamina","體力",snapshot["max_stamina"],Color(RESOURCE_COLORS[1]))
	resource_meter(636,531,300,"mana","魔力",snapshot["max_mana"],Color(RESOURCE_COLORS[2]))
	if snapshot["hp"]>0 and snapshot["hp"]<=.25*snapshot.get("max_hp",100):
		draw_rect(Rect2(ORIGIN,Vector2(720,432)),Color("#e57e78a0"),false,3)
	var attempt=snapshot.get("special")
	if attempt!=null:
		draw_rect(Rect2(155,118,455,122),Color("#172126f5"))
		var i=int(attempt["index"])
		var prompt=" → ".join(PackedStringArray(attempt["pattern"]))
		if attempt["mode"]=="rhythm":
			var remaining=int(attempt["start"])+int(attempt.get("first",8))+int(attempt.get("step",10))*i-int(snapshot["tick"])
			prompt="下一拍 "+str(attempt["pattern"][i])+"｜"+("現在按！" if absi(remaining)<=2 else "%.1f 秒" % (remaining*.1))
		text_at(Vector2(175,151),prompt,24,Color("#ffe09a"))
		var remaining_total=maxi(0,int(attempt["deadline"])-int(snapshot["tick"]))
		text_at(Vector2(175,185),"%d / %d　剩餘 %.1f 秒" % [i,attempt["pattern"].size(),remaining_total*.1],20)
		for j in range(attempt["pattern"].size()):
			var center=Vector2(411+j*35,172)
			draw_circle(center,14,Color("#d6b36d") if j<i else Color("#2d3d48"))
			draw_arc(center,15,0,TAU,24,Color("#f8dfa4") if j==i else Color("#8c8b83"),2,true)
			text_at(center+Vector2(-5,5),str(attempt["pattern"][j]),15,Color("#18222b") if j<i else Color("#f2e4c8"))
		var smooth_remaining=maxf(0,float(remaining_total)-minf(1,(clock-last_snapshot_at)*10))
		var fraction=clampf(smooth_remaining/maxf(1,float(attempt["deadline"])-float(attempt["start"])),0,1)
		bar(Vector2(175,204),405,fraction,1,Color("#ed675a") if fraction<.3 else Color("#efc36f"))
	elif snapshot.get("special_ready",false):
		text_at(Vector2(764,478),str(snapshot.get("commit_status",{}).get("name","承諾能力")),17,Color("#ffe09a"))
		text_at(Vector2(764,502),bindings.label("sequence")+" 序列 / "+bindings.label("rhythm")+" 節奏",16,Color("#ffe09a"))
	elif not snapshot.get("commit_status",{}).is_empty():
		var progress:Dictionary=snapshot["commit_status"]
		text_at(Vector2(764,478),str(progress["name"]),17,Color("#c2b794"))
		text_at(Vector2(764,502),"%d / %d · CD %.1fs" % [progress["count"],progress["required"],float(progress["cooldown"])/10],15)
		if int(progress.get("charge_required",0))>0:
			text_at(Vector2(764,458),"蓄勢 %.1f / 30s" % (float(progress.get("charge",0))/10),15,Color("#b7e6b5"))
	text_at(Vector2(30,605),"WASD 移動   Q/E 旋轉   方向鍵 面向   C 自動面向   P 拾取",16)
	text_at(Vector2(30,626),"%s 普攻  %s 重擊  %s 防禦  %s 閃避  %s 附魔  %s 屏障  %s 干擾  F5 返回" % [bindings.label("hunt_strike"),bindings.label("hunt_heavy"),bindings.label("guard"),bindings.label("hunt_evade"),bindings.label("enchant"),bindings.label("ward"),bindings.label("disrupt")],16,Color("#c4b1ed"))

	if snapshot.get("observer","off")!="off":
		draw_rect(Rect2(24,586,918,50),Color("#18232b"))
		text_at(Vector2(34,605),str(snapshot.get("observer_note",""))+"｜移動 "+str(snapshot.get("observer_moves",0))+"／拉距 "+str(snapshot.get("observer_retreats",0))+"／施法 "+str(snapshot.get("observer_casts",0)),16,Color("#efd39b"))
		text_at(Vector2(34,628),"F8 切換個人視角   F11 暫停   F5 返回" if snapshot.get("observer")=="duel" else "F11 暫停／繼續     F12 接管主角     F5 返回",18)
		if snapshot.get("observer_paused",false):text_at(Vector2(304,115),"觀察已暫停",24,Color("#efd39b"))
	if snapshot.has("survival"):
		var survival:Dictionary=snapshot["survival"]
		var home:Vector2=tile(survival["home"])
		if in_view(home):
			draw_circle(home,13,Color("#98be8e"))
			text_at(home+Vector2(-15,-18),"營地",16,Color("#c8edb8"))
		draw_rect(Rect2(24,586,918,50),Color("#18232b"))
		text_at(Vector2(34,605),str(snapshot.get("observer_note",""))+"｜口糧 "+str(survival["rations"])+"｜飢餓 "+str(survival.get("hunger",0)),16,Color("#efd39b"))
		text_at(Vector2(34,628),"R 營地休整（10秒／1份口糧）｜WASD 移動｜F9 魔法｜F5 返回",16)
	if snapshot.has("replay_info"):
		var r:Dictionary=snapshot["replay_info"]
		draw_rect(Rect2(24,586,918,50),Color("#18232b"))
		text_at(Vector2(34,605),"戰鬥回放 %.1f / %.1f 秒  ×%s %s" % [float(r["index"])/10,float(r["frames"]-1)/10,str(r["speed"]),"暫停" if r["paused"] else ""],17)
		text_at(Vector2(34,628),"Space 暫停｜左右鍵 ±5秒｜1~4 倍速｜Esc 離開",16)
	# One cinematic release effect, with no duplicated success/completion window.
	for e in snapshot.get("visual_events",[]):
		if e.get("kind")=="commit_release" and e.get("actor")==snapshot.get("actor"):
			var age=(float(snapshot["tick"])-float(e["tick"]))/10
			if age>=0 and age<.65:fx.finisher(self,age,str(e.get("name","")))
	if snapshot.get("chapter",false):
		draw_chapter_hud()
	if snapshot.get("hp",100)<=0 and death_pose_done.get(snapshot.get("actor","a"),false):
		draw_rect(Rect2(248,254,464,106),Color("#172126ed"))
		draw_rect(Rect2(248,254,464,106),Color("#ad6e61"),false,2)
		text_at(Vector2(390,295),"你已死亡",30,Color("#ed9488"))
		text_at(Vector2(330,334),"F5 返回實驗場入口",20)

func draw_chapter_scene():
	for o in snapshot.get("objects",[]):
		var p=tile(o["tile"])
		var color=Color("#b9a16c") if o["state"]=="natural" else Color("#738d7b")
		if o["kind"]=="farm_plot":
			color=Color("#b29c64") if o.get("owned_plot",false) else Color("#695d4d")
			draw_rect(Rect2(p-Vector2(11,9),Vector2(22,18)),color)
			for n in range(3):draw_line(p+Vector2(-8+n*8,-6),p+Vector2(-8+n*8,6),Color("#3a4b3e"),2)
		elif o["state"]!="dropped":
			draw_rect(Rect2(p-Vector2(8,8),Vector2(16,16)),color)
			if o["kind"] in ["market","tax_office","magic_notes"]:text_at(p+Vector2(-20,-13),o["label"],14)
	for door in snapshot.get("doors",[]):
		var p=tile(door["tile"])
		draw_rect(Rect2(p-Vector2(11,11),Vector2(22,22)),Color("#bda16d") if door["open"] else Color("#855e59"))
		text_at(p+Vector2(-20,-13),str(door["label"]),15)
func draw_chapter_hud():
	draw_rect(Rect2(752,86,190,432),Color("#1d2b30"))
	var minute=int(snapshot["minute"])
	text_at(Vector2(764,113),str(snapshot["place"]),20,Color("#efd39b"))
	text_at(Vector2(764,145),"第 %d 天 %02d:%02d" % [floori(minute/1440.0)+1,floori(minute/60.0)%24,minute%60],19)
	text_at(Vector2(764,175),"飢餓 %.0f / 100" % snapshot["hunger"],17)
	text_at(Vector2(764,202),"時間 ×%d" % snapshot["speed"],17)
	var labels={"announced":"黃昏前準備","active":"狩獵進行中","ended":"黎明已至"}
	text_at(Vector2(764,234),labels.get(snapshot["phase"],""),19,Color("#e4c690"))
	if snapshot.get("night_form")!=null:
		var forms={"ice":"寒冰迷霧","lava":"熔岩地裂","swamp":"劇毒沼澤"}
		text_at(Vector2(764,262),forms.get(snapshot["night_form"],""),17,Color("#eaa284"))
	if snapshot.get("returned",false):text_at(Vector2(764,291),"第一夜存活・已返村",17,Color("#a8d18f"))
	if snapshot["phase"]=="announced":
		var fields=snapshot.get("fields",{})
		text_at(Vector2(764,263),"耕地 %d / %d" % [fields.get("cultivated",0),fields.get("allocated",0)],17)
		text_at(Vector2(764,287),"種子 %d  錢 %d" % [fields.get("seed",0),fields.get("coins",0)],17)
	text_at(Vector2(764,333),"I 附近互動",18)
	text_at(Vector2(764,359),"F6 儲存 / F7 讀取",16)
	text_at(Vector2(764,385),"F8 時間速度",17)
	text_at(Vector2(764,415),"F5 主選單 / F9 魔法",16)
	if not snapshot.get("chapter",false):
		var counts:Dictionary=snapshot.get("training",{})
		var total=0
		for k in counts:total+=int(counts[k])
		text_at(Vector2(764,438),"有效技巧練習 %d" % total,15)
	var study=snapshot.get("knowledge",{}).get("active")
	var cast=snapshot.get("cast")
	if study!=null:
		var progress=clampf((float(snapshot["minute"])-float(study["start"]))/maxf(1,float(study["due"])-float(study["start"])),0,1)
		text_at(Vector2(764,310),"研讀 %d%%" % roundi(progress*100),16,Color("#cbb5ed"))
		bar(Vector2(764,316),164,progress,1,Color("#cbb5ed"))
	elif cast!=null:
		text_at(Vector2(764,310),"魔法詠唱中",17,Color("#cbb5ed"))
	text_at(Vector2(764,447),"AI：規則式" if snapshot.get("ai_mode","basic")=="basic" else "AI：本地模型",16,Color("#a8bdb6"))
	if str(snapshot.get("ai_error",""))!="":text_at(Vector2(764,470),"模型曾逾時／失敗",15,Color("#e5aa8a"))
	draw_rect(Rect2(24,31,918,48),Color("#172126"))
	text_at(Vector2(24,50),str(snapshot.get("objective","")).substr(0,49),17,Color("#efd39b"))
	text_at(Vector2(24,74),str(snapshot.get("notice","")).substr(0,52),17)

func drive_combat_demo():
	if demo_busy or snapshot.is_empty():return
	if clock>230:
		push_error("combat demo timeout");get_tree().quit(2);return
	if snapshot.get("lobby",false):
		if demo_stage==0:
			demo_stage=1
			send_command({"action":"duel_self","id":"spellblade"})
			send_command({"action":"duel_opponent","id":"lancer"})
			send_command({"action":"duel_policy_a","id":"utility"})
			send_command({"action":"duel_policy_b","id":"bt"})
			send_command({"action":"enter","scenario":"pvp"})
		elif demo_stage==2:
			demo_stage=3
			send_command({"action":"lab_preset","id":"lancer"})
			send_command({"action":"lab_policy","id":"utility"})
			send_command({"action":"lab_monster","id":"sentinel"})
			send_command({"action":"enter","scenario":"observe_large"})
		return
	var t=int(snapshot.get("tick",0))
	if t==demo_last_tick:return
	demo_last_tick=t
	demo_busy=true
	queue_redraw()
	await RenderingServer.frame_post_draw
	if demo_draw_tick!=t or demo_drawn_actors<1:
		push_error("Combat demo did not draw current actors");get_tree().quit(23);return
	var state_key=str(snapshot.get("people",[]))+str(snapshot.get("beast"))+str(snapshot.get("beast_hp"))
	if state_key!=demo_previous:demo_activity+=1;demo_previous=state_key
	if demo_drawn_actors>=2:demo_motion["both"]=int(demo_motion.get("both",0))+1
	if replay_capture_dir!="" and DisplayServer.get_name()!="headless":
		var image=get_viewport().get_texture().get_image()
		var prefix="pvp" if demo_stage==1 else "pve"
		if image==null or image.is_empty() or image.save_png(replay_capture_dir.path_join("%s-%04d.png" % [prefix,demo_frame]))!=OK:
			push_error("combat demo capture failed");get_tree().quit(2);return
	demo_frame+=1
	demo_busy=false
	if demo_stage==1 and (t>=200 or float(snapshot.get("hp",100))<=0 or not snapshot.get("people",[]).any(func(p):return p.get("id")=="b" and float(p.get("hp",0))>0)):
		if demo_activity<5 or int(demo_motion.get("both",0))<5:
			push_error("PvP capture lacks visible combat activity");get_tree().quit(24);return
		print("COMBAT_VISIBLE pvp frames=",demo_frame," activity=",demo_activity," both=",demo_motion.get("both",0))
		demo_stage=2;demo_frame=0;demo_last_tick=-1;demo_activity=0;demo_motion.clear();demo_previous="";send_command({"action":"reset"})
	elif demo_stage==3 and (t>=200 or float(snapshot.get("hp",100))<=0 or float(snapshot.get("beast_hp",100))<=0):
		if demo_activity<5 or int(demo_motion.get("both",0))<5:
			push_error("PvE capture lacks visible combat activity");get_tree().quit(25);return
		print("COMBAT_VISIBLE pve frames=",demo_frame," activity=",demo_activity," both=",demo_motion.get("both",0))
		print("GODOT_COMBAT_DEMO_OK");get_tree().quit(0)

func drive_tape_render():
	if demo_busy or not snapshot.has("replay_info"):return
	if clock>240:push_error("Replay render timeout");get_tree().quit(26);return
	var info:Dictionary=snapshot["replay_info"]
	var index=int(info["index"])
	if index==tape_last:return
	tape_last=index;demo_busy=true
	queue_redraw()
	await RenderingServer.frame_post_draw
	if demo_draw_tick!=int(snapshot.get("tick",-1)) or demo_drawn_actors<1:
		push_error("Replay did not render actors");get_tree().quit(27);return
	if demo_drawn_actors>=2:tape_both+=1
	if replay_capture_dir!="" and DisplayServer.get_name()!="headless":
		var im=get_viewport().get_texture().get_image()
		if im==null or im.is_empty() or im.save_png(replay_capture_dir.path_join("replay-%04d.png" % index))!=OK:
			push_error("Replay frame capture failed");get_tree().quit(28);return
	demo_busy=false
	if index>=int(info["frames"])-1:
		if tape_both<5 and snapshot.get("perspective","")=="":push_error("Replay lacks visible opponents");get_tree().quit(29);return
		print("GODOT_REPLAY_RENDER_OK frames=",index+1," both=",tape_both);get_tree().quit(0)
	else:send_command({"action":"replay_next"})
