"""Physical inscriptions, not legal title or authentication."""
MAX_MARKS = 4
MAX_TEXT = 40
MARKABLE = frozenset(("stone", "wood"))

def valid_text(text):
    return isinstance(text, str) and 0 < len(text) <= MAX_TEXT and text == text.strip() and text.isprintable()

def validate(obj):
    if "marks" not in obj:
        return
    marks = obj["marks"]
    if (obj["kind"] not in MARKABLE | {"lost_parcel"} or not isinstance(marks, list)
            or not 1 <= len(marks) <= MAX_MARKS or not all(valid_text(m) for m in marks)):
        raise ValueError("Invalid physical marks")

def description(obj):
    return "；".join("上方有個記號：「" + m + "」" for m in obj.get("marks", []))

def label(obj):
    detail = description(obj)
    return obj["label"] + ("｜" + detail if detail else "")

def can_mark(obj, actor):
    return (obj["kind"] in MARKABLE and obj["state"] == "carried"
            and obj["owner"] == actor and len(obj.get("marks", [])) < MAX_MARKS)

def perform(world, actor, action):
    oid = action.get("object_id")
    obj = world.objects.get(oid) if isinstance(oid, str) else None
    def result(ok, message, minutes=0, **kw):
        return {"ok": ok, "message": message, "minutes": minutes, **kw}
    if obj is None or not can_mark(obj, actor):
        return result(False, "Cannot mark this item")
    text = action.get("text")
    text = text.strip() if isinstance(text, str) else text
    if not valid_text(text):
        return result(False, "Invalid mark text")
    c = world.characters[actor]
    if c.stamina < 1:
        return result(False, "Insufficient stamina")
    obj.setdefault("marks", []).append(text)
    c.stamina -= 1
    if not world.realtime:
        world.advance_time(5, actor, "mark")
    return result(True, "Mark added", 5, object_label=label(obj))
