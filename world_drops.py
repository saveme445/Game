"""Physical custody after death; same object IDs, no duplication."""
def release_dead(w):
    changed=False
    for o in w.objects.values():
        if o["state"]=="carried" and w.characters[o["owner"]].hp<=0:
            c=w.characters[o["owner"]]
            o.update(state="dropped",owner=None,location=c.location)
            o.pop("tile",None)
            changed=True
    if changed: w.sync()
