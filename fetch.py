import json, os, sys, time, urllib.request, urllib.parse

KEY = os.environ.get("LAT_API_KEY") or "lap_YzQkntEu-fshrvtQBnWo2ZHKg2NzDO7pt39kc1l-Rpw"

def find(o):
    """Return the dict that holds the member list."""
    if isinstance(o, dict):
        if isinstance(o.get("members"), list): return o
        for v in o.values():
            r = find(v)
            if r: return r

out, ok = [], 0
for a in json.load(open("config.json"))["alliances"]:
    s, t = a["server"], a["tag"]
    row = {"server": s, "tag": t, "rank": a["rank"], "group": a["group"], "members": []}
    try:
        url = f"https://api.lastasylumtracker.com/v1/alliances/{s}/{urllib.parse.quote(t, safe='')}"
        req = urllib.request.Request(url, headers={"X-API-Key": KEY, "User-Agent": "fcw-scout/1.0"})
        al = find(json.load(urllib.request.urlopen(req, timeout=60)))
        row["name"] = al.get("name", t)
        for m in al["members"]:
            row["members"].append({k: m.get(k) for k in
              ("name","power","x","y","active","shielding","shield_scanned_at")}
              | {"level": m.get("lv") or m.get("level") or m.get("sanctuary_level")})
        ok += 1
    except Exception as e:
        row["error"] = str(e)
        print(s, t, e)
    out.append(row)
    time.sleep(2)

if not ok: sys.exit("No alliance could be fetched: check config.json and the key")
os.makedirs("_site", exist_ok=True)
json.dump({"updated": int(time.time()), "alliances": out}, open("_site/data.json", "w"))
