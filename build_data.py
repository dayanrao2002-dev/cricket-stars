"""Step 1: OpenCricket API se 10 players ka data laa kar players.json mein save karta hai.

Ye script SIRF EK BAAR apne laptop par chalani hai. Is ke baad website ko API ya key ki
zaroorat nahin rehti (data players.json se aata hai), isliye monthly quota bhi bachta hai.
Key screen par nazar nahin aati aur kahin save nahin hoti.
"""
import datetime
import getpass
import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://opencricketapi.com"

# (display name, country, naam ka pehla harf, search ke liye surname)
PLAYERS = [
    ("Virat Kohli", "India", "V", "kohli"),
    ("Rohit Sharma", "India", "R", "sharma"),
    ("Babar Azam", "Pakistan", "B", "azam"),
    ("Joe Root", "England", "J", "root"),
    ("Kane Williamson", "New Zealand", "K", "williamson"),
    ("Jasprit Bumrah", "India", "J", "bumrah"),
    ("Pat Cummins", "Australia", "P", "cummins"),
    ("Ben Stokes", "England", "B", "stokes"),
    ("Kagiso Rabada", "South Africa", "K", "rabada"),
    ("Travis Head", "Australia", "T", "head"),
]

KEY = getpass.getpass("Apni OpenCricket key paste karo (screen par nazar nahin aayegi), phir Enter: ").strip()
print("Key length:", len(KEY), "| oc_live_ se shuru:", KEY.startswith("oc_live_"))

_last_call = 0.0


def api(path, params=None):
    """Free plan: 10 requests/minute, isliye har call ke beech 6.5 second ruk-te hain."""
    global _last_call
    wait = 6.5 - (time.time() - _last_call)
    if wait > 0:
        time.sleep(wait)
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    for _ in range(3):
        req = urllib.request.Request(
            url, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json", "User-Agent": "cricket-student-project"}
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                _last_call = time.time()
                return json.loads(r.read().decode("utf-8")), r.headers.get("X-Quota-Remaining")
        except urllib.error.HTTPError as e:
            _last_call = time.time()
            body = e.read().decode("utf-8", "replace")
            if e.code == 429 and "monthly" not in body:
                time.sleep(int(e.headers.get("Retry-After", "15")))
                continue
            raise RuntimeError(f"HTTP {e.code}: {body[:300]}")
    raise RuntimeError("Teen koshishon ke baad bhi fail")


def find_players(obj, out=None):
    """Response mein jahan bhi player_ se shuru hone wali id ho, wo items jama karta hai."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        if isinstance(obj.get("id"), str) and obj["id"].startswith("player_"):
            out.append(obj)
        for v in obj.values():
            find_players(v, out)
    elif isinstance(obj, list):
        for v in obj:
            find_players(v, out)
    return out


def num(d, *keys):
    for k in keys:
        d = (d or {}).get(k)
    return d if isinstance(d, (int, float)) else 0


def build_entry(display, country, p):
    career = p.get("career") or {}
    runs = sum(num(v, "batting", "runs") for v in career.values())
    wkts = sum(num(v, "bowling", "wickets") for v in career.values())
    hundreds = sum(num(v, "batting", "hundreds") for v in career.values())
    fifties = sum(num(v, "batting", "fifties") for v in career.values())
    if wkts >= 100 and runs >= 3000:
        role = "All-rounder"
    elif wkts >= 100:
        role = "Bowler"
    else:
        role = "Batter"
    teams = sorted(p.get("teams") or [], key=lambda t: -(t.get("matches") or 0))
    return {
        "id": p.get("id"),
        "name": display,
        "full_name": p.get("full_name") or p.get("name"),
        "country": country,
        "role": role,
        "matches": p.get("matches") or 0,
        "first_date": p.get("first_date"),
        "last_date": p.get("last_date"),
        "teams": [t.get("name") for t in teams[:3]],
        "totals": {"runs": runs, "wickets": wkts, "hundreds": hundreds, "fifties": fifties},
        "formats": {f: career[f] for f in ("Test", "ODI", "T20") if f in career},
    }


results = []
for display, country, initial, surname in PLAYERS:
    print(f"\n>> {display} dhoondh rahe hain...")
    try:
        found, _ = api("/v1/search", {"q": surname, "type": "player", "limit": 10})
        cands = find_players(found)
        picked = [c for c in cands if str(c.get("name", "")).lower().startswith(initial.lower())] or cands
        best = None
        for c in picked[:3]:
            prof, remaining = api(f"/v1/players/{c['id']}")
            p = prof.get("data", prof) if isinstance(prof, dict) else {}
            if best is None or (p.get("matches") or 0) > (best.get("matches") or 0):
                best = p
        if not best:
            print("   Nahin mila, aage barhte hain.")
            continue
        entry = build_entry(display, country, best)
        results.append(entry)
        print(f"   OK -> API mein naam: {best.get('name')} | matches: {entry['matches']} | role: {entry['role']} | quota baqi: {remaining}")
    except Exception as e:
        print("   Masla:", e)

if not results:
    raise SystemExit("\nKoi player nahin mila. Ooper ka output mujhe bhej do.")

with open("players.json", "w", encoding="utf-8") as f:
    json.dump(
        {"updated": datetime.date.today().isoformat(), "source": "OpenCricket API", "players": results},
        f, ensure_ascii=False, indent=1,
    )
print(f"\nKhatam! {len(results)} players players.json mein save ho gaye.")
print("Ab 'python app.py' chalao aur browser mein http://127.0.0.1:5000 kholo.")