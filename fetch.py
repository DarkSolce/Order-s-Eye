import json, os, sys, time, urllib.request, urllib.parse

KEY = os.environ.get("LAT_API_KEY") or "lap_YzQkntEu-fshrvtQBnWo2ZHKg2NzDO7pt39kc1l-Rpw"

def find(o):
    """Return the dict that holds the member list."""
    if isinstance(o, dict):
        if isinstance(o.get("members"), list): return o
        for v in o.values():
            r = find(v)
            if r: return r

# One key per group (a LAT_API_KEY_n secret overrides it)
DEFAULTS = {1: KEY,
    2: "lap_ml3ALyuDFWjhumZ9jZquwLD5wKs5wnn4uE71dVFL6q0",
    3: "lap_LE4xFbdR8entRrcemlQ95FRrBAq7IwvCKsgI-ghBWKU",
    4: "lap_igX5mCXpuCIvE4v15J_jm-n-FDz4UzODG8Jceb8yWeo",
    5: "lap_e2hB8M31ArQAG9Xf-iFj9P5rlv2Vt5dOQHf32HH8zME"}
KEYS = {g: os.environ.get(f"LAT_API_KEY_{g}") or k for g, k in DEFAULTS.items()}

out, ok = [], 0
for a in json.load(open("config.json"))["alliances"]:
    s, t = a["server"], a["tag"]
    row = {"server": s, "tag": t, "rank": a["rank"], "group": a["group"], "members": []}
    try:
        url = f"https://api.lastasylumtracker.com/v1/alliances/{s}/{urllib.parse.quote(t, safe='')}"
        req = urllib.request.Request(url, headers={"X-API-Key": KEYS[a["group"]], "User-Agent": "fcw-scout/1.0"})
        al = find(json.load(urllib.request.urlopen(req, timeout=60)))
        row["name"] = al.get("name", t)
        for m in al["members"]:
            row["members"].append({k: m.get(k) for k in
              ("uid","name","power","x","y","active","shielding","shield_scanned_at")}
              | {"level": m.get("lv") or m.get("level") or m.get("sanctuary_level")})
        ok += 1
    except Exception as e:
        row["error"] = str(e)
        print(s, t, e)
    out.append(row)
    time.sleep(2)

if not ok: sys.exit("No alliance could be fetched: check config.json and the key")
os.makedirs("_site", exist_ok=True)
# Squads: 1 request per player, filled in gradually
PER_GROUP = 230  # squads per group and per run
os.makedirs("cache", exist_ok=True); os.makedirs("_site/squads", exist_ok=True)
try: C = json.load(open("cache/squads.json"))
except (OSError, ValueError): C = {}

def squads_of(o):
    if isinstance(o, dict):
        if isinstance(o.get("squads"), list): return o["squads"]
        for v in o.values():
            r = squads_of(v)
            if r is not None: return r

for g in range(1, 6):
    # never loaded first (strongest first), then the oldest
    todo = sorted((C.get(str(m["uid"]), {}).get("t", 0), -(m["power"] or 0), str(m["uid"]))
                  for a in out if a["group"] == g for m in a["members"] if m.get("uid"))
    for *_, uid in todo[:PER_GROUP]:
        try:
            req = urllib.request.Request(f"https://api.lastasylumtracker.com/v1/players/{uid}/squads",
                                         headers={"X-API-Key": KEYS[g], "User-Agent": "fcw-scout/1.0"})
            found = squads_of(json.load(urllib.request.urlopen(req, timeout=60)))
            C[uid] = {"t": int(time.time()), "s": found or []}
        except Exception as e:
            print("group", g, "squads", uid, e)
            if getattr(e, "code", 0) in (401, 429): break
            C[uid] = {"t": int(time.time()), "s": C.get(uid, {}).get("s", [])}
        time.sleep(1)
json.dump(C, open("cache/squads.json", "w"))
for i, a in enumerate(out):
    json.dump({str(m["uid"]): C[str(m["uid"])] for m in a["members"] if str(m.get("uid")) in C},
              open(f"_site/squads/{i}.json", "w"))
json.dump({"updated": int(time.time()), "alliances": out}, open("_site/data.json", "w"))
