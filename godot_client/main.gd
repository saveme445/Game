extends Node2D

const CELL = 24.0
const ORIGIN = Vector2(24, 86)
const HERO = ["..hhh...",".hhhh...","..ss....",".bbbb...","bbbbb...","..bb....",".d..d...",".d..d..."]
const BEAST = ["..w.w.w.....",".wwwwwwww...","..gggggggg..","tgggggggegg.","..gggggggg..","..d.d..d.d..","..d.d..d.d.."]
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
var connection_failed = false
var saw_reset = false
var font: Font
var terrain_layer: Node2D

func _ready():
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	font = ThemeDB.fallback_font
	print("CLAUSUS_USER_DATA_DIR=",OS.get_user_data_dir())
	sprites["hero"] = pixel_sprite(HERO, {"h":Color("#55443b"),"s":Color("#e0ad85"),"b":Color("#d3aa62"),"d":Color("#34454c")})
	sprites["npc"] = pixel_sprite(HERO, {"h":Color("#55443b"),"s":Color("#e0ad85"),"b":Color("#6996a6"),"d":Color("#34454c")})
	sprites["beast"] = pixel_sprite(BEAST, {"w":Color("#bdc4ad"),"g":Color("#536a62"),"d":Color("#34473f"),"e":Color("#ffac50"),"t":Color("#65786e")})
	terrain_layer = Node2D.new()
	add_child(terrain_layer)
	terrain_layer.z_index = -1
	terrain_layer.draw.connect(draw_ground)
	terrain_layer.queue_redraw()
	smoke = "--smoke" in OS.get_cmdline_user_args()
	var port = 18765
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			port = int(arg.substr(7))
	var err = sock.connect_to_host("127.0.0.1",port)
	if err != OK:
		status_line = "無法連線，請先啟動 Python 引擎"
		if smoke: get_tree().quit(2)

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

func _unhandled_key_input(event):
	if not event is InputEventKey or not event.pressed or event.echo: return
	var code = event.physical_keycode
	var actions = {KEY_J:"hunt_strike",KEY_K:"hunt_heavy",KEY_L:"guard",KEY_SPACE:"hunt_evade",KEY_TAB:"lock",KEY_F5:"reset",KEY_ENTER:"start"}
	var spells = {KEY_1:"enchant",KEY_2:"ward",KEY_3:"disrupt"}
	if actions.has(code): send_command({"action":actions[code]})
	elif spells.has(code): send_command({"action":"magic","spell":spells[code]})

func _process(delta):
	clock += delta
	sock.poll()
	if sock.get_status()==StreamPeerTCP.STATUS_CONNECTED:
		var n = sock.get_available_bytes()
		if n>0:
			var result = sock.get_data(n)
			if result[0]==OK: incoming.append_array(result[1])
		while true:
			var end = incoming.find(10)
			if end<0:break
			var parsed = JSON.parse_string(incoming.slice(0,end).get_string_from_utf8())
			incoming = incoming.slice(end+1)
			if parsed is Dictionary:
				if snapshot.get("terrain",[])!=parsed.get("terrain",[]):terrain_layer.queue_redraw()
				if int(parsed.get("tick",0))<int(snapshot.get("tick",0)):drawn.clear()
				snapshot = parsed
				last_snapshot_at = clock
				status_line = "已連線｜本地世界引擎"
	elif sock.get_status()==StreamPeerTCP.STATUS_ERROR or sock.get_status()==StreamPeerTCP.STATUS_NONE:
		status_line = "引擎未連線"
	if clock-last_snapshot_at>5.0 and not connection_failed:
		connection_failed=true
		status_line="連線逾時：請關閉視窗並查看本次 run_logs"
		push_error("No bridge snapshot for 5 seconds")
	if connection_failed:
		queue_redraw()
		if smoke:get_tree().quit(4)
		return
	if not snapshot.is_empty():
		for person in snapshot.get("people",[]):
			var id = person["id"]
			var target = tile(person["tile"])
			drawn[id] = drawn.get(id,target).lerp(target,minf(1.0,delta*14))
		if snapshot.get("beast")!=null:
			var target = tile(snapshot["beast"])
			drawn["beast"] = drawn.get("beast",target).lerp(target,minf(1.0,delta*14))
		elapsed_move += delta
		if elapsed_move>=0.10 and not smoke:
			elapsed_move = 0
			var d = Vector2i.ZERO
			if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):d=Vector2i.UP
			elif Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):d=Vector2i.DOWN
			elif Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):d=Vector2i.LEFT
			elif Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):d=Vector2i.RIGHT
			if not get_window().has_focus():d=Vector2i.ZERO
			if d!=Vector2i.ZERO or d!=last_direction:
				send_command({"action":"move_intent","direction":[d.x,d.y],"sprint":Input.is_physical_key_pressed(KEY_SHIFT)})
			last_direction=d
		if smoke and not smoke_sent:
			smoke_sent=true
			var key=InputEventKey.new()
			key.pressed=true;key.physical_keycode=KEY_K
			_unhandled_key_input(key)
			send_command({"action":"move_intent","direction":[1,0]})
			key.physical_keycode=KEY_1
			_unhandled_key_input(key)
		if smoke and snapshot.get("cast")!=null and str(snapshot.get("stage","")).contains("出招"):
			saw_parallel=true
		if smoke and int(snapshot.get("move_attack_ticks",0))>0 and int(snapshot.get("parallel_ticks",0))>0 and (snapshot.get("effects",{}).has("enchant") or snapshot.get("magic_note","")=="附魔完成"):
			print("GODOT_BRIDGE_OK: keyboard, parallel cast, snapshots, overlap_ticks=",snapshot["parallel_ticks"])
			get_tree().quit(0)
	if smoke:
		smoke_timeout+=delta
		if smoke_timeout>12:
			push_error("Godot bridge smoke timed out: "+str(snapshot))
			get_tree().quit(3)
	queue_redraw()

func tile(p) -> Vector2:
	return ORIGIN+Vector2(float(p[0]),float(p[1]))*CELL+Vector2(CELL/2,CELL/2)

func text_at(p:Vector2,value:String,size:int=18,col:Color=Color("#eee5d5")):
	draw_string(font,p,value,HORIZONTAL_ALIGNMENT_LEFT,-1,size,col)

func draw_ground():
	terrain_layer.draw_rect(Rect2(0,0,960,640),Color("#172126"))
	terrain_layer.draw_rect(Rect2(ORIGIN,Vector2(720,432)),Color("#35483e"))
	for y in range(18):
		for x in range(30):
			var p=ORIGIN+Vector2(x,y)*CELL
			var c=Color("#34443b") if (x*7+y*11)%5<2 else Color("#35453b")
			terrain_layer.draw_rect(Rect2(p,Vector2(24,24)),c)
			if (x*13+y*17)%23==0:
				terrain_layer.draw_rect(Rect2(p+Vector2(5,6),Vector2(3,6)),Color("#61745b"))
				terrain_layer.draw_rect(Rect2(p+Vector2(8,4),Vector2(3,4)),Color("#758767"))
	for p in snapshot.get("terrain",[]):
		terrain_layer.draw_rect(Rect2(tile(p)-Vector2(11,11),Vector2(22,22)),Color("#59463e"))
		terrain_layer.draw_rect(Rect2(tile(p)-Vector2(6,7),Vector2(12,5)),Color("#80675a"))

func bar(p:Vector2,width:float,value:float,cap:float,color:Color):
	draw_rect(Rect2(p,Vector2(width,9)),Color("#343c3e"))
	draw_rect(Rect2(p,Vector2(width*clampf(value/maxf(cap,1),0,1),9)),color)

func _draw():
	text_at(Vector2(24,30),"CLAUSUS  /  Godot 戰鬥實驗場",24,Color("#efd39b"))
	text_at(Vector2(24,58),status_line,17)
	if snapshot.is_empty():return
	if not snapshot.get("started",false):
		text_at(Vector2(24,79),"尚未開始｜按 Enter 或任一有效操作開始",17,Color("#f4d69d"))
	var swing=snapshot.get("swing")
	if swing!=null:
		for p in swing.get("cells",[swing["tile"]]):
			draw_rect(Rect2(tile(p)-Vector2(12,12),Vector2(24,24)),Color("#ac4b39"))
			draw_rect(Rect2(tile(p)-Vector2(11,11),Vector2(22,22)),Color("#ffb27a"),false,2)
	for cid in snapshot.get("corpses",{}):
		draw_rect(Rect2(tile(snapshot["corpses"][cid])-Vector2(10,4),Vector2(20,8)),Color("#685854"))
	for drop in snapshot.get("drops",[]):
		draw_rect(Rect2(tile(drop["tile"])-Vector2(3,3),Vector2(6,6)),Color("#eed19b"))
	for person in snapshot.get("people",[]):
		var id=person["id"]
		var p:Vector2=drawn.get(id,tile(person["tile"]))
		var is_hero:bool=id==snapshot["actor"]
		var tex:Texture2D=sprites["hero"] if is_hero else sprites["npc"]
		draw_rect(Rect2(p+Vector2(-10,8),Vector2(20,4)),Color("#26342c"))
		draw_texture_rect(tex,Rect2(p-Vector2(15,21),Vector2(30,30)),false)
		var hostile:bool=person.get("hostile",false)
		if is_hero:
			draw_arc(p+Vector2(0,9),12,0,TAU,20,Color("#ffe09a"),2)
		elif hostile or person["hp"]<100:
			bar(p+Vector2(-12,-29),24,person["hp"],100,Color("#df8978") if hostile else Color("#bfc98b"))
		if is_hero or hostile:
			text_at(p+Vector2(-12,-32),"你" if is_hero else str(person["name"]),16,Color("#f6dc9d") if is_hero else Color("#ffae9a"))
		var pending=person.get("pending")
		if pending!=null:
			var facing=Vector2(pending.get("facing",[1,0])[0],pending.get("facing",[1,0])[1])
			var endpoint=p+facing*float(pending.get("reach",1))*CELL
			draw_line(p,endpoint,Color("#f5db9f"),3)
			draw_arc(p,16,-0.7+facing.angle(),0.7+facing.angle(),12,Color("#f7d797"),2)
		if person.get("guard"):draw_arc(p,15,0,TAU,24,Color("#a0ddeb"),2)
		if is_hero and snapshot.get("cast")!=null:draw_arc(p,19,clock*3,clock*3+4.6,20,Color("#ba9dec"),3)
		if str(person.get("flash",""))!="":text_at(p+Vector2(-8,-28),str(person["flash"]),16,Color("#ffc69c"))
	if snapshot.get("beast")!=null:
		var p:Vector2=drawn.get("beast",tile(snapshot["beast"]))
		draw_texture_rect(sprites["beast"],Rect2(p-Vector2(24,16),Vector2(48,28)),false,Color.WHITE if snapshot["beast_hp"]>0 else Color("#6b6562"))
		if snapshot.get("locked"):draw_arc(p,28,0,TAU,24,Color("#eacb81"),2)
		if snapshot["beast_hp"]>0:
			bar(p+Vector2(-22,-25),44,snapshot["beast_hp"],snapshot["beast_max"],Color("#db815f"))
			text_at(p+Vector2(-30,-32),"棘脊獵獸",16,Color("#f9c095"))
		if swing!=null:text_at(p+Vector2(-20,34),str(swing.get("kind","撲擊"))+"！",17,Color("#ffb077"))
		if str(snapshot.get("beast_flash",""))!="":text_at(p+Vector2(-10,-47),str(snapshot["beast_flash"]),18,Color("#ffdaaa"))
	draw_rect(Rect2(752,86,190,432),Color("#1d2b30"))
	text_at(Vector2(764,112),"人物狀態",21)
	text_at(Vector2(764,132),"生命 %.0f" % snapshot["hp"])
	bar(Vector2(764,142),164,snapshot["hp"],100,Color("#d77b69"))
	text_at(Vector2(764,179),"體力 %.0f" % snapshot["stamina"])
	bar(Vector2(764,188),164,snapshot["stamina"],snapshot["max_stamina"],Color("#a2c58c"))
	text_at(Vector2(764,225),"魔力 %.0f" % snapshot["mana"])
	bar(Vector2(764,234),164,snapshot["mana"],snapshot["max_mana"],Color("#9fa9ec"))
	text_at(Vector2(764,275),"下一個戰技",19,Color("#efd39b"))
	var labels={"hunt_strike":"J 普攻","hunt_heavy":"K 重擊","guard":"L 防禦","hunt_evade":"空白 閃避","enchant":"附魔","ward":"護持","disrupt":"干擾"}
	var y=301
	if snapshot.get("queue",[]).is_empty():text_at(Vector2(764,y),"—",17,Color("#81969a"))
	for v in snapshot.get("queue",[]):
		text_at(Vector2(764,y),str(labels.get(v,v)),17);y+=24
	text_at(Vector2(764,351),"魔法",19,Color("#bca8ec"))
	y=379
	var casting=snapshot.get("cast")
	if casting!=null:
		text_at(Vector2(764,y),str(labels.get(casting["spell"],""))+" 詠唱中",16);y+=21
	for v in snapshot.get("magic_queue",[]):
		text_at(Vector2(764,y),str(labels.get(v,v)),16);y+=21
	draw_rect(Rect2(24,530,918,42),Color("#1d2b30"))
	var movement="移動中" if snapshot.get("move_intent",[0,0])!=[0,0] else "待命"
	text_at(Vector2(36,556),movement+"  ｜  "+str(snapshot.get("stage","")),19,Color("#efd39b"))
	text_at(Vector2(24,580),"WASD 移動   J 普攻   K 重擊   L 防禦   Space 閃避   Tab 鎖定",18)
	text_at(Vector2(24,609),"1 附魔   2 護持   3 干擾   F5 重開實驗場  ｜ "+str(snapshot.get("magic_note","")),18,Color("#c4b1ed"))
