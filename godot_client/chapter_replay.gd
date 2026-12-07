extends RefCounted
# A test-only player policy. Reads the same visible positions, obstacles,
# resource values and contextual actions as the client; never edits world state.
const DIRS=[Vector2i(1,0),Vector2i(-1,0),Vector2i(0,1),Vector2i(0,-1)]
func point(a)->Vector2i:return Vector2i(int(a[0]),int(a[1]))
func distance(a:Vector2i,b:Vector2i)->int:return absi(a.x-b.x)+absi(a.y-b.y)
func legal(p:Vector2i,blocked:Dictionary)->bool:return p.x>=0 and p.x<30 and p.y>=0 and p.y<18 and not blocked.has(p)
func separation(p:Vector2i,threats:Array)->int:
	var d=1000
	for q in threats:d=mini(d,distance(p,q))
	return d
func decide(s:Dictionary)->Array:
	var out:Array=[]
	if float(s["hunger"])>=40 and int(s["food"])>0:out.append({"action":"chapter_action","value":{"action":"eat"}})
	if s["location"]!="World/Wilderness":return out
	var p=Vector2i(-1,-1)
	var threats:Array=[]
	var blocked:Dictionary={}
	for q in s.get("solid",[]):blocked[point(q)]=true
	for person in s["people"]:
		var q=point(person["tile"])
		if person["id"]==s["actor"]:p=q
		else:
			blocked[q]=true
			if person["hostile"]:threats.append(q)
	if p.x<0:return out
	if s.get("beast")!=null and float(s["beast_hp"])>0:
		var q=point(s["beast"]);blocked[q]=true;threats.append(q)
	if s["phase"]=="ended":
		for row in s["choices"]:
			if row["action"].get("action")=="move" and row["action"].get("destination")=="World/Home":
				out.append({"action":"chapter_action","value":row["action"]})
				return out
	if int(s["combat_tick"])<int(s["move_ready"]):return out
	if s.get("swing")!=null:
		for q in s["swing"].get("cells",[s["swing"]["tile"]]):blocked[point(q)]=true
	if not threats.is_empty() and s["phase"]!="ended" and separation(p,threats)>11:
		out.append({"action":"move_intent","direction":[0,0]});return out
	var queue:Array=[p]
	var first:Dictionary={p:Vector2i.ZERO}
	var dist:Dictionary={p:0}
	var index=0
	while index<queue.size():
		var current:Vector2i=queue[index];index+=1
		for d in DIRS:
			var n:Vector2i=current+d
			if first.has(n) or not legal(n,blocked):continue
			first[n]=d if current==p else first[current]
			dist[n]=int(dist[current])+1
			queue.append(n)
	var target=p
	var best=-1e20
	var goal=Vector2i(3,17) if s["phase"]=="ended" else Vector2i(26,16)
	for q in queue:
		var score:float
		if s["phase"]=="ended" or threats.is_empty():
			score=-1000*distance(q,goal)-int(dist[q])
			if score>best:best=score;target=q
		else:
			var exits=0
			for d in DIRS:
				if legal(q+d,blocked):exits+=1
			score=separation(q,threats)+.6*exits-.08*int(dist[q])
			if score>best+0.000001 or (absf(score-best)<0.000001 and (int(dist[q])<int(dist[target]) or (dist[q]==dist[target] and (q.x>target.x or (q.x==target.x and q.y>target.y))))):
				best=score;target=q
	var direction:Vector2i=first[target]
	var sprint=not threats.is_empty() and separation(p,threats)<=3 and float(s["stamina"])>=25
	out.append({"action":"move_intent","direction":[direction.x,direction.y],"sprint":sprint})
	return out
