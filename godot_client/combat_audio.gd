extends RefCounted
# Original short synthesized cues, no bundled third-party samples.
var muted=false
var seen=0
var players:Dictionary={}
func reset():seen=0
func setup(owner:Node):
	for kind in ["impact","guard","slash","beat","finish"]:
		var player=AudioStreamPlayer.new()
		player.stream=wave(kind)
		player.volume_db=-17
		player.max_polyphony=3
		owner.add_child(player)
		players[kind]=player
func wave(kind:String)->AudioStreamWAV:
	var rate=22050
	var duration=.19 if kind=="finish" else .10
	var count=int(rate*duration)
	var data=PackedByteArray();data.resize(count*2)
	var rng=12345
	for i in range(count):
		var t=float(i)/rate
		var envelope=pow(maxf(0,1-t/duration),2)
		rng=(rng*1103515245+12345)&0x7fffffff
		var noise=float(rng%1000)/500-1
		var value=0.0
		match kind:
			"impact":value=sin(TAU*(170*t-300*t*t))*.7+noise*.3
			"guard":value=sin(TAU*1240*t)*.45+sin(TAU*1873*t)*.35+noise*.2
			"slash":value=noise*.62+sin(TAU*(650*t-1900*t*t))*.38
			"beat":value=sin(TAU*740*t)*.8
			"finish":value=sin(TAU*440*t)*.5+sin(TAU*660*t)*.3
		data.encode_s16(i*2,int(clampf(value*envelope,-1,1)*25000))
	var stream=AudioStreamWAV.new()
	stream.format=AudioStreamWAV.FORMAT_16_BITS;stream.mix_rate=rate;stream.data=data
	return stream
func consume(snapshot:Dictionary):
	# Server serials prevent repeat sound on delta retransmission. Reset on new session/rewind.
	var mapping={"hit":"impact","block":"guard","perfect_guard":"guard","backstab":"slash","armor_break":"guard","commit_beat":"beat","commit_hit":"finish","defeat":"finish","silent_cast":"beat","area_cast":"finish"}
	for event in snapshot.get("visual_events",[]):
		var serial=int(event.get("serial",0))
		if serial<=seen:continue
		seen=serial
		var kind=str(mapping.get(event.get("kind"),""))
		if not muted and players.has(kind):players[kind].play()
