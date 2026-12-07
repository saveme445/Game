extends RefCounted
# All progress uses server ticks. The client never decides a hit.
const ICONS={"fire_source":"火","gas_flow":"風","energy_transfer":"導","magic_circle":"陣","amplify":"增","compress":"聚","reshape":"形","heat_extract":"冷","water_control":"水","phase_change":"冰","material_bind":"合","energy_store":"蓄","trigger":"印","force_field":"盾","impulse":"力","dissipate":"吸","sense":"感","phase_mod":"波","counter_field":"逆","bio_sense":"生","tissue_repair":"癒","metabolic":"息","bio_energy":"能","pressure":"壓","feedback":"迴","attention":"心"}
func tint(spell:String)->Color:
	if spell in ["ember","fire_source","fire_fan","enchant"]:return Color("#ffc078")
	if spell in ["frost","frost_lance","ice_floor","heat_extract","phase_change"]:return Color("#a9e2ff")
	if spell in ["mist","gas_flow","stride"]:return Color("#c5e5e8")
	if spell in ["mend","vigor","tissue_repair","bio_energy"]:return Color("#bde79e")
	return Color("#d2b4ff")
func ring(canvas:Node2D,center:Vector2,cast:Dictionary,t:float,font:Font):
	var ratio=clampf((t-float(cast["start"]))/maxf(1,float(cast["due"])-float(cast["start"])),0,1)
	var col=tint(str(cast["spell"]))
	var layer_index=0
	for layer in cast.get("rings",[]):
		var radius=39.0+layer_index*12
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
			canvas.draw_string(font,pos+Vector2(-6,4),str(ICONS.get(node,"?")),HORIZONTAL_ALIGNMENT_LEFT,-1,12,col)
		layer_index+=1
func event(canvas:Node2D,e:Dictionary,origin:Vector2,age:float,cell:float):
	if age<0 or age>.65:return
	var k=str(e["kind"])
	var face=Vector2(e.get("facing",[1,0])[0],e.get("facing",[1,0])[1])
	if k=="strike":
		var a=face.angle()
		var r=cell*float(e["reach"])
		var col=Color("#ffe0a0") if e["heavy"] else Color("#edf4dc")
		col.a=1-age/.65
		canvas.draw_arc(origin,r,a-1.1+age,a+.8+age,20,col,5 if e["heavy"] else 3,true)
		for q in e["cells"]:
			var p=Vector2(24,86)+Vector2(q[0]+.5,q[1]+.5)*cell
			canvas.draw_circle(p,4+age*10,Color(col,.35*(1-age/.65)))
	elif k=="magic":
		var col=tint(str(e["spell"]))
		col.a=1-age/.65
		if e["spell"] in ["ember","frost","frost_lance","fire_fan"]:
			# Short release streak, not a second independently simulated projectile.
			canvas.draw_line(origin+face*12,origin+face*(18+age*48),col,5,true)
		else:canvas.draw_arc(origin,12+age*42,0,TAU,32,col,3,true)
	elif k=="guard":canvas.draw_arc(origin,19+age*8,0,TAU,24,Color(0.65,0.9,1,1-age/.65),2,true)
	elif k=="dodge":
		var dest=Vector2(e["destination"][0]-e["origin"][0],e["destination"][1]-e["origin"][1])*cell
		for i in range(3):canvas.draw_circle(origin+dest*(i/3.0),7,Color(0.7,0.85,0.95,.25*(1-age/.65)))
	elif k=="interrupt":canvas.draw_arc(origin,22+age*12,0,TAU,24,Color(1,.4,.4,1-age/.65),2,true)
