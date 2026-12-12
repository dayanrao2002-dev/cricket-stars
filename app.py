"""Cricket Stars: Flask website jo players.json se data dikhati hai.

players.json banane ke liye pehle build_data.py chalao (ek baar). Website ko API key nahin chahiye.
"""
import json
import os

from flask import Flask, render_template, send_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=BASE_DIR)

DATA_FILE = os.path.join(BASE_DIR, "players.json")

# Har country ke liye 3 letters aur 2 rang (card ki khoobsurti ke liye)
COUNTRY_STYLE = {
    "India": ("IND", "#1e88e5", "#00c2ff"),
    "Pakistan": ("PAK", "#0b8f4d", "#7bed9f"),
    "England": ("ENG", "#e53935", "#ff8a80"),
    "Australia": ("AUS", "#fbc02d", "#43a047"),
    "New Zealand": ("NZL", "#37474f", "#90a4ae"),
    "South Africa": ("RSA", "#2e7d32", "#ffd54f"),
}

# Agar players.json na mile to ye sirf naam/country dikhata hai (stats nahin banaye jaate)
SAMPLE = [
    {"name": n, "country": c, "role": r}
    for n, c, r in [
        ("Virat Kohli", "India", "Batter"), ("Rohit Sharma", "India", "Batter"),
        ("Babar Azam", "Pakistan", "Batter"), ("Joe Root", "England", "Batter"),
        ("Kane Williamson", "New Zealand", "Batter"), ("Jasprit Bumrah", "India", "Bowler"),
        ("Pat Cummins", "Australia", "Bowler"), ("Ben Stokes", "England", "All-rounder"),
        ("Kagiso Rabada", "South Africa", "Bowler"), ("Travis Head", "Australia", "Batter"),
    ]
]


def load_players():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
        players, source, updated = data["players"], data.get("source", "OpenCricket API"), data.get("updated", "")
    except (OSError, ValueError, KeyError):
        players, source, updated = SAMPLE, "", ""
    for p in players:
        code, c1, c2 = COUNTRY_STYLE.get(p.get("country"), ("INT", "#7e57c2", "#b39ddb"))
        p["code"], p["c1"], p["c2"] = code, c1, c2
        p["initials"] = "".join(w[0] for w in p["name"].split()[:2]).upper()
        # Ek hi team ke 2 naam (Bangalore/Bengaluru) ko ek bana kar duplicate hata do
        seen = []
        for t in p.get("teams") or []:
            t = (t or "").replace("Bangalore", "Bengaluru")
            if t and t not in seen:
                seen.append(t)
        p["teams"] = seen
    return players, source, updated


@app.route("/")
def home():
    players, source, updated = load_players()
    return render_template("index.html", players=players, source=source, updated=updated)


@app.route("/eda")
def eda():
    """eda.py ki banayi hui report dikhata hai (pehle 'python eda.py' chalana hota hai)."""
    path = os.path.join(BASE_DIR, "eda_report.html")
    if not os.path.exists(path):
        return "EDA report not found. Run: python eda.py", 404
    return send_file(path)


if __name__ == "__main__":
    app.run(debug=True)