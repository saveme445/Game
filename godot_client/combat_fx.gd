extends RefCounted
# All progress uses server ticks. The client never decides a hit.
const ICONS={"fire_source":"火","gas_flow":"風","energy_transfer":"導","magic_circle":"陣","amplify":"增","compress":"聚","reshape":"形","heat_extract":"冷","water_control":"水","phase_change":"冰","material_bind":"合","energy_store":"蓄","trigger":"印","force_field":"盾","impulse":"力","dissipate":"吸","sense":"感","phase_mod":"波","counter_field":"逆","bio_sense":"生","tissue_repair":"癒","metabolic":"息","bio_energy":"能","pressure":"壓","feedback":"迴","attention":"心"}
func glyph(canvas:Node2D,p:Vector2,node:String,c:Color):
	# Tiny original vector pictograms; less than one tile in screen space.
	var x=Vector2(5,0)
	var y=Vector2(0,5)
	match node:
		"fire_source":
			canvas.draw_colored_polygon(PackedVector2Array([p-y*1.3,p+Vector2(5,1),p+Vector2(3,5),p+Vector2(-3,5),p+Vector2(-5,0),p+Vector2(-1,-2)]),c)
		"water_control":
			canvas.draw_colored_polygon(PackedVector2Array([p-y*1.2,p+Vector2(4,0),p+Vector2(4,4),p+Vector2(0,6),p+Vector2(-4,4),p+Vector2(-4,0)]),c)
		"phase_change","heat_extract":
			for i in range(3):
				var d=Vector2.from_angle(i*PI/3)*6
				canvas.draw_line(p-d,p+d,c,1.5,true)
		"gas_flow","pressure":
			for i in range(3):
				canvas.draw_line(p+Vector2(-6,i*4-4),p+Vector2(5,i*4-5),c,1.4,true)
			if node=="pressure":canvas.draw_line(p+y,p-y,c,1.3,true)
		"energy_transfer","bio_energy":
			canvas.draw_polyline(PackedVector2Array([p+Vector2(1,-6),p+Vector2(-4,0),p+Vector2(3,0),p+Vector2(-1,6)]),c,1.7,true)
		"magic_circle","feedback":
			canvas.draw_arc(p,5,0,TAU,18,c,1.4,true)
			if node=="magic_circle":canvas.draw_polyline(PackedVector2Array([p-y,p+x,p+y,p-x,p-y]),c,1.2,true)
			else:canvas.draw_line(p+x,p+Vector2(1,-3),c,1.5,true)
		"force_field","dissipate":
			canvas.draw_polyline(PackedVector2Array([p+Vector2(-5,-5),p+Vector2(5,-5),p+Vector2(4,2),p+y,p+Vector2(-4,2),p+Vector2(-5,-5)]),c,1.4,true)
			if node=="dissipate":canvas.draw_line(p-x,p+x,c,1.3,true)
		"amplify","impulse":
			var d=Vector2.UP if node=="amplify" else Vector2.RIGHT
			var side=d.rotated(PI/2)
			canvas.draw_line(p-d*5,p+d*5,c,1.7,true)
			canvas.draw_polyline(PackedVector2Array([p+d*1+side*4,p+d*5,p+d*1-side*4]),c,1.7,true)
		"compress","energy_store":
			canvas.draw_circle(p,2,c)
			for i in range(4):
				var d=Vector2.from_angle(i*PI/2)
				canvas.draw_line(p+d*7,p+d*3,c,1.5,true)
			if node=="energy_store":canvas.draw_rect(Rect2(p-Vector2(6,6),Vector2(12,12)),c,false,1)
		"reshape","material_bind":
			canvas.draw_polyline(PackedVector2Array([p-y,p+x,p+y,p-x,p-y]),c,1.4,true)
			if node=="material_bind":canvas.draw_line(p-x,p+x,c,1.4,true)
		"sense","bio_sense":
			canvas.draw_arc(p,5,0,TAU,18,c,1.2,true)
			canvas.draw_circle(p,2,c)
			if node=="bio_sense":canvas.draw_line(p-y,p+y,c,1.2,true)
		"phase_mod","counter_field":
			var wave=PackedVector2Array()
			for i in range(13):wave.append(p+Vector2(i-6,sin(i*PI/4)*3))
			canvas.draw_polyline(wave,c,1.5,true)
			if node=="counter_field":canvas.draw_line(p-y,p+y,c,1,true)
		"tissue_repair":
			canvas.draw_line(p-x,p+x,c,2.5,true)
			canvas.draw_line(p-y,p+y,c,2.5,true)
		"metabolic":
			canvas.draw_polyline(PackedVector2Array([p-x,p+Vector2(-2,0),p+Vector2(0,-5),p+Vector2(2,4),p+x]),c,1.5,true)
		"attention","trigger":
			canvas.draw_circle(p,2,c)
			canvas.draw_rect(Rect2(p-Vector2(5,5),Vector2(10,10)),c,false,1.3)
			if node=="trigger":canvas.draw_line(p,p+y,c,1.5,true)
		_:
			canvas.draw_circle(p,3,c)
func tint(spell:String)->Color:
	if spell in ["ember","fire_source","fire_fan","enchant"]:return Color("#ffc078")
	if spell in ["frost","frost_lance","ice_floor","heat_extract","phase_change"]:return Color("#a9e2ff")
	if spell in ["mist","gas_flow","stride"]:return Color("#c5e5e8")
	if spell in ["mend","vigor","tissue_repair","bio_energy"]:return Color("#bde79e")
	return Color("#d2b4ff")
func ring(canvas:Node2D,center:Vector2,cast:Dictionary,t:float,_font:Font):
	var ratio=clampf((t-float(cast["start"]))/maxf(1,float(cast["due"])-float(cast["start"])),0,1)
	var col=tint(str(cast["spell"]))
	var layer_index=0
	for layer in cast.get("rings",[]):
		var radius=maxf(68.0,float(cast.get("circle_size",1))*12.0)+layer_index*16
		var c=center+Vector2(0,layer_index*-8)
		canvas.draw_arc(c,radius,-PI/2,-PI/2+TAU*maxf(.01,minf(1,ratio*3)),48,col,2,true)
		canvas.draw_arc(c,radius+4,-PI/2,-PI/2+TAU*maxf(.01,minf(1,ratio*2.5)),48,Color(col,.45),1,true)
		var points:Array=[]
		for q in layer["points"]:points.append(c+Vector2(q[0],q[1])*radius*.82)
		var edges:Array=layer["edges"]
		for i in range(edges.size()):
			var e=edges[i]
			var progress=clampf((ratio-.22)*2.5*edges.size()-i,0,1)
			if progress>0:
				var a:Vector2=points[int(e[0])]
				var b:Vector2=points[int(e[1])]
				canvas.draw_line(a,a.lerp(b,progress),Color(col,.85),1.7,true)
		for i in range(points.size()):
			var progress=clampf((ratio-.36)*2.2*points.size()-i,0,1)
			if progress<=0:continue
			var pos:Vector2=points[i]
			var node=str(layer["nodes"][i])
			canvas.draw_circle(pos,9,Color("#182433"),true,-1,true)
			canvas.draw_arc(pos,9,0,TAU*progress,20,col,1.5,true)
			glyph(canvas,pos,node,col)
		layer_index+=1
func event(canvas:Node2D,e:Dictionary,origin:Vector2,age:float,cell:float,view_origin:Vector2=Vector2.ZERO):
	if age<0 or age>.8:return
	var fade=clampf(1-age/.8,0,1)
	var k=str(e["kind"])
	var face=Vector2(e.get("facing",[1,0])[0],e.get("facing",[1,0])[1])
	if k=="strike":
		var a=face.angle()
		var r=cell*float(e["reach"])
		var col=Color("#ffe0a0") if e["heavy"] else Color("#edf4dc")
		col.a=maxf(0,1-age/.8)
		var verb=str(e.get("verb","hunt_strike"))
		if verb in ["thrust","long_thrust","spear_lunge","spear_stop","quick_cut","close_slash","dagger_backcut","staff_jab"]:
			canvas.draw_line(origin+face*8,origin+face*r,col,3 if verb in ["thrust","long_thrust"] else 2,true)
		elif verb=="staff_circle":canvas.draw_arc(origin,r,0,TAU,24,col,3,true)
		else:canvas.draw_arc(origin,r,a-1.1+age,a+.8+age,20,col,5 if e["heavy"] or verb=="great_cleave" else 3,true)
		for q in e["cells"]:
			var p=Vector2(24,86)+(Vector2(q[0]+.5,q[1]+.5)-view_origin)*cell
			canvas.draw_circle(p,4+age*10,Color(col,.35*(maxf(0,1-age/.8))))
	elif k=="shadow_laser":
		# Render only the visible segment, not a giant off-screen polygon.
		var rect=Rect2(24,86,720,432)
		for q in e.get("cells",[]):
			var center=Vector2(24,86)+(Vector2(q[0]+.5,q[1]+.5)-view_origin)*cell
			if not rect.has_point(center):continue
			canvas.draw_rect(Rect2(center-Vector2.ONE*cell*.5,Vector2.ONE*cell),Color(0.35,0.86,1,fade*.48))
			canvas.draw_line(center-face*cell*.5,center+face*cell*.5,Color(0.88,0.99,1,fade),cell*.40,true)
			canvas.draw_line(center-face*cell*.5,center+face*cell*.5,Color(1,1,1,fade*.9),cell*.13,true)
	elif k=="magic" or k=="area_cast":
		var col=tint(str(e["spell"]))
		col.a=maxf(0,1-age/.8)
		var cells:Array=e.get("cells",[])
		if k=="area_cast":
			var radius=float(e.get("size",5))*cell*.52
			for i in range(3):
				canvas.draw_arc(origin,radius*(.65+.2*i)+age*30,age*2,TAU+age*2,64,Color(col,fade*.8),3.0-i*.6,true)
			for i in range(24):
				var d=Vector2.from_angle(i*TAU/24+age)
				canvas.draw_line(origin+d*radius*.68,origin+d*(radius+age*32),Color(col,fade*.7),2,true)
			canvas.draw_circle(origin,radius,Color(col,fade*.07))
		if not cells.is_empty():
			for q in cells:
				var center=Vector2(24,86)+(Vector2(q[0]+.5,q[1]+.5)-view_origin)*cell
				canvas.draw_rect(Rect2(center-Vector2(10,10),Vector2(20,20)),Color(col,.12))
				if e["spell"] in ["ember","frost","frost_lance"]:
					canvas.draw_line(center-face*8,center+face*8,col,4,true)
				elif e["spell"]=="fire_fan":canvas.draw_circle(center,7,Color(col,.4))
				elif e["spell"]=="ice_floor":canvas.draw_polyline(PackedVector2Array([center+Vector2(-8,4),center+Vector2(0,-8),center+Vector2(8,4)]),col,2,true)
		else:canvas.draw_arc(origin,12+age*30,0,TAU,32,col,2,true)
	elif k=="hit":
		var c=Color(1,.85,.53,fade)
		var heavy=bool(e.get("heavy",false))
		canvas.draw_circle(origin,13+age*24,Color(c,fade*.16))
		canvas.draw_arc(origin,8+age*38,0,TAU,32,Color(c,fade*.7),3 if heavy else 1.5,true)
		for i in range(6):
			var d=Vector2.from_angle(i*TAU/6)
			canvas.draw_line(origin+d*(3+age*16),origin+d*(9+age*23),c,2,true)
	elif k=="guard":canvas.draw_arc(origin,19+age*8,0,TAU,24,Color(0.65,0.9,1,maxf(0,1-age/.8)),2,true)
	elif k=="dodge":
		var dest=Vector2(e["destination"][0]-e["origin"][0],e["destination"][1]-e["origin"][1])*cell
		for i in range(3):canvas.draw_circle(origin+dest*(i/3.0),7,Color(0.7,0.85,0.95,.25*(maxf(0,1-age/.8))))
	elif k=="interrupt":canvas.draw_arc(origin,22+age*12,0,TAU,24,Color(1,.4,.4,maxf(0,1-age/.8)),2,true)

	elif k in ["block","perfect_guard","perfect_dodge","backstab","armor_break","commit_start","commit_beat","commit_release","commit_hit","commit_fail","defeat","silent_cast","monster_windup"]:
		var col=Color("#7de6f5") if k in ["block","perfect_guard","perfect_dodge"] else Color("#ff817d") if k in ["backstab","commit_fail","monster_windup"] else Color("#c5adff") if k=="silent_cast" else Color("#ffdb85")
		col.a=fade
		var radius=18+age*44
		if k!="commit_beat":canvas.draw_arc(origin,radius,0,TAU,48,col,2,true)
		if k!="commit_beat":canvas.draw_arc(origin,radius+7,0,TAU,48,Color(col,fade*.25),1.0,true)
		for i in range(4 if k=="commit_beat" else 8):
			var d=Vector2.from_angle(i*TAU/10+float(e.get("serial",0))*.17)
			canvas.draw_line(origin+d*(radius*.65),origin+d*(radius+7),col,2,true)
		if k=="backstab":
			for sign_dir in [-1,1]:
				var d=Vector2(1,sign_dir).normalized()
				canvas.draw_line(origin-d*26,origin+d*26,Color(col,fade),4,true)
		if k=="armor_break":
			for i in range(6):
				var d=Vector2.from_angle(i*TAU/6)
				var p=origin+d*radius
				canvas.draw_colored_polygon(PackedVector2Array([p+d*7,p+d.rotated(2)*5,p+d.rotated(-2)*5]),col)
		if k=="commit_beat":
			for i in range(int(e.get("index",1))):
				canvas.draw_circle(origin+Vector2((i-1)*11,-25),4,col)
func weapon(canvas:Node2D,p:Vector2,face:Vector2,kind:String,phase:float,team:Color):
	if kind=="unarmed":return
	var hand=p+face*8+Vector2(0,-4)
	var length=18.0
	match kind:
		"greatsword":length=30
		"spear":length=34
		"dagger":length=13
		"staff":length=25
		"bow":length=20
	var d=face.rotated(-.75*(1-phase))
	var tip=hand+d*length
	if kind=="bow":
		var side=d.rotated(PI/2)
		canvas.draw_polyline(PackedVector2Array([hand+side*10,hand+d*7,hand-side*10,hand+side*10]),Color("#d5af76"),2,true)
	else:
		canvas.draw_line(hand,tip,Color("#1b232b"),6 if kind=="greatsword" else 4,true)
		canvas.draw_line(hand,tip,Color("#bca37f") if kind in ["staff","spear"] else Color("#e6eced"),3 if kind=="greatsword" else 2,true)
		if kind=="spear":canvas.draw_line(tip-d*7,tip,Color("#e6eced"),4,true)
		if kind=="staff":canvas.draw_circle(tip,3,team)
		if kind in ["short_sword","greatsword","dagger"]:canvas.draw_line(hand+d.rotated(PI/2)*4,hand-d.rotated(PI/2)*4,team,2,true)

func finisher(canvas:Node2D,age:float,skill:String):
	var fade=clampf(1-age/.65,0,1)
	# Edge-only cinematic burst: preserve visibility of the center and avoid full-screen white flash.
	var col=Color("#edcf88") if skill!="星環解放" else Color("#b6a5ff")
	for i in range(12):
		var y=86.0+i*36
		var reach=130.0*fade*(.55+float(i%3)*.23)
		canvas.draw_line(Vector2(24,y),Vector2(24+reach,y+8),Color(col,fade*.8),3,true)
		canvas.draw_line(Vector2(744,y),Vector2(744-reach,y-8),Color(col,fade*.8),3,true)
	canvas.draw_rect(Rect2(24,86,720,432),Color(col,fade*.8),false,4)
