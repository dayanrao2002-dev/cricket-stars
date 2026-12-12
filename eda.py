"""Step 2 (EDA): players.json ko samajhta hai aur charts + findings ki report banata hai.

Koi bhari library nahin chahiye: sirf Python ki apni (statistics, csv, json). Charts SVG mein bante hain.
Chalana:  python eda.py
Natija:   eda_report.html (browser mein kholo) aur players_clean.csv
"""
import csv
import json
import os
import statistics
import sys
from html import escape

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ 1) LOAD
try:
    with open(os.path.join(BASE_DIR, "players.json"), encoding="utf-8") as f:
        data = json.load(f)
except OSError:
    sys.exit("players.json nahin mili. Pehle 'python build_data.py' chalao.")

# ------------------------------------------------------------------ 2) TRANSFORM (saaf table banana)


def to_num(v):
    """Missing ya ghalat value ko None bana deta hai (pandas ke NaN jaisa)."""
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


players, fmt_rows = [], []
for p in data["players"]:
    t = p.get("totals") or {}
    first = to_num(int(p["first_date"][:4])) if p.get("first_date") else None
    last = to_num(int(p["last_date"][:4])) if p.get("last_date") else None
    row = {
        "player": p["name"], "country": p["country"], "role": p["role"], "matches": to_num(p.get("matches")),
        "runs": to_num(t.get("runs")), "wickets": to_num(t.get("wickets")),
        "hundreds": to_num(t.get("hundreds")), "fifties": to_num(t.get("fifties")),
        "career_years": (last - first) if first and last else None,
    }
    row["runs_per_match"] = round(row["runs"] / row["matches"], 2) if row["runs"] is not None and row["matches"] else None
    players.append(row)
    for fmt, v in (p.get("formats") or {}).items():
        b, w = v.get("batting") or {}, v.get("bowling") or {}
        fmt_rows.append({
            "player": p["name"], "format": fmt, "innings": to_num(b.get("innings")), "runs": to_num(b.get("runs")),
            "average": to_num(b.get("average")), "strike_rate": to_num(b.get("strike_rate")),
            "wickets": to_num(w.get("wickets")), "economy": to_num(w.get("economy")),
        })

if not players or not fmt_rows:
    sys.exit("Data khali hai. 'python build_data.py' dobara chalao.")

cols = list(players[0].keys())
with open(os.path.join(BASE_DIR, "players_clean.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(players)

# ------------------------------------------------------------------ 3) EDA: numbers
print("=" * 60)
print(f"DATA KA SHAPE: {len(players)} players x {len(cols)} columns, {len(fmt_rows)} player-format rows")
print("\nMISSING VALUES (players table):")
for c in cols:
    print(f"  {c:15s} {sum(1 for r in players if r[c] is None)}")
print("\nSUMMARY STATS:")
for c in ["matches", "runs", "wickets", "hundreds"]:
    vals = [r[c] for r in players if r[c] is not None]
    print(f"  {c:10s} min {min(vals):>8,}  median {statistics.median(vals):>10,.1f}  mean {statistics.mean(vals):>10,.1f}  max {max(vals):>8,}")


print("\nPLAYERS (country ke saath):")
print(f"  {'Player':18s}{'Country':14s}{'Role':13s}{'Matches':>8s}{'Runs':>9s}{'Wkts':>7s}{'100s':>6s}")
for r in sorted(players, key=lambda r: r["runs"] or 0, reverse=True):
    print(f"  {r['player']:18s}{r['country']:14s}{r['role']:13s}{r['matches'] or 0:>8,}{r['runs'] or 0:>9,}{r['wickets'] or 0:>7,}{r['hundreds'] or 0:>6}")

country_stats = {}
for r in players:
    s = country_stats.setdefault(r["country"], {"players": 0, "runs": 0, "wickets": 0})
    s["players"] += 1
    s["runs"] += r["runs"] or 0
    s["wickets"] += r["wickets"] or 0
print("\nCOUNTRY KE HISAAB SE:")
print(f"  {'Country':14s}{'Players':>8s}{'Runs':>10s}{'Wickets':>9s}")
for k, s in sorted(country_stats.items(), key=lambda kv: -kv[1]["runs"]):
    print(f"  {k:14s}{s['players']:>8}{s['runs']:>10,}{s['wickets']:>9,}")


def corr(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    try:
        return statistics.correlation([p[0] for p in pairs], [p[1] for p in pairs])
    except (statistics.StatisticsError, ValueError):
        return None  # kam data ya sab barabar


insights = []
top = max(players, key=lambda r: r["runs"] or 0)
insights.append(f"Most runs: <b>{escape(top['player'])}</b> ({escape(top['country'])}) with {top['runs']:,} runs in {top['matches']:,} matches.")
topw = max(players, key=lambda r: r["wickets"] or 0)
insights.append(f"Most wickets: <b>{escape(topw['player'])}</b> ({escape(topw['country'])}) with {topw['wickets']:,} wickets.")
bat = [r for r in fmt_rows if (r["innings"] or 0) >= 20 and r["average"] is not None]
if bat:
    b = max(bat, key=lambda r: r["average"])
    insights.append(f"Best batting average (min 20 innings): <b>{escape(b['player'])}</b> in {b['format']} ({b['average']:.2f}).")
    s = [r for r in bat if r["strike_rate"] is not None]
    if s:
        s = max(s, key=lambda r: r["strike_rate"])
        insights.append(f"Fastest scorer (min 20 innings): <b>{escape(s['player'])}</b> in {s['format']} (strike rate {s['strike_rate']:.1f}).")
role_count = {}
for r in players:
    role_count[r["role"]] = role_count.get(r["role"], 0) + 1
insights.append("Roles: " + ", ".join(f"{n} {k.lower()}{'s' if n > 1 else ''}" for k, n in role_count.items()) + ".")
bc, bs = max(country_stats.items(), key=lambda kv: kv[1]["runs"])
insights.append(f"Country with the most runs in this group: <b>{escape(bc)}</b> ({bs['runs']:,} runs from {bs['players']} player{'s' if bs['players'] > 1 else ''}).")
c = corr([r["matches"] for r in players], [r["runs"] for r in players])
if c is not None:
    how = ("more matches usually means more runs" if c >= 0.5 else
           "more matches does not mean more runs here" if c <= -0.5 else
           "only a weak link between matches played and runs scored")
    insights.append(f"Correlation between matches and runs is {c:.2f}: {how}.")
for line in insights:
    print("-", line.replace("<b>", "").replace("</b>", ""))

# ------------------------------------------------------------------ 4) EDA: charts (SVG)
GOLD, RED, BLUE, GREEN, PURPLE = "#ffd23f", "#ff4d6d", "#00c2ff", "#2ee59d", "#b39ddb"
ROLE_COLOR = {"Batter": GREEN, "Bowler": RED, "All-rounder": GOLD}
FMT_COLOR = {"Test": RED, "ODI": BLUE, "T20": GOLD}
short = lambda name: escape(name.split()[-1])


def legend(entries, x, y):
    out = ""
    for i, (label, color) in enumerate(entries):
        out += f'<rect x="{x + i * 95}" y="{y}" width="11" height="11" rx="3" fill="{color}"/><text x="{x + i * 95 + 16}" y="{y + 10}">{escape(label)}</text>'
    return out


def hbar(rows, series_colors, legend_labels=None, full=False):
    """rows = [(label, [values])]  ->  horizontal (grouped) bar chart. full=True: poora label (country ke liye)."""
    n = len(series_colors)
    row_h, left, width = 14 * n + 12, (130 if full else 95), 640
    mx = max(v for _, vals in rows for v in vals if v is not None) or 1
    top = 26 if legend_labels else 8
    h = top + row_h * len(rows) + 6
    out = f'<svg viewBox="0 0 {width} {h}" role="img">'
    if legend_labels:
        out += legend(list(zip(legend_labels, series_colors)), left, 4)
    for i, (label, vals) in enumerate(rows):
        y = top + i * row_h
        out += f'<text x="{left - 8}" y="{y + row_h / 2 + 3}" text-anchor="end">{escape(label) if full else short(label)}</text>'
        for k, v in enumerate(vals):
            bw = (v or 0) / mx * (width - left - 70)
            by = y + 4 + k * 14
            colr = series_colors[k] if isinstance(series_colors[k], str) else series_colors[k][i]
            out += f'<rect x="{left}" y="{by}" width="{max(bw, 1):.1f}" height="11" rx="3" fill="{colr}"/>'
            out += f'<text x="{left + bw + 5:.1f}" y="{by + 9}">{v:,}</text>' if v is not None else ""
    return out + "</svg>"


def scatter(points, xlabel, ylabel, legend_entries):
    """points = [(x, y, label, color)]"""
    W, H, L, R, T, B = 640, 380, 58, 20, 30, 44
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    px, py = (x1 - x0) * 0.08 or 1, (y1 - y0) * 0.08 or 1
    x0, x1, y0, y1 = x0 - px, x1 + px, y0 - py, y1 + py
    if min(xs) >= 0:
        x0 = max(x0, 0)  # runs/wickets kabhi negative nahin hote
    if min(ys) >= 0:
        y0 = max(y0, 0)
    sx = lambda v: L + (v - x0) / (x1 - x0) * (W - L - R)
    sy = lambda v: H - B - (v - y0) / (y1 - y0) * (H - B - T)
    out = f'<svg viewBox="0 0 {W} {H}" role="img">' + legend(legend_entries, L, 6)
    for i in range(5):
        gx, gy = x0 + (x1 - x0) * i / 4, y0 + (y1 - y0) * i / 4
        out += f'<line x1="{sx(gx):.1f}" y1="{T}" x2="{sx(gx):.1f}" y2="{H - B}" class="grid"/><text x="{sx(gx):.1f}" y="{H - B + 15}" text-anchor="middle">{gx:,.0f}</text>'
        out += f'<line x1="{L}" y1="{sy(gy):.1f}" x2="{W - R}" y2="{sy(gy):.1f}" class="grid"/><text x="{L - 6}" y="{sy(gy) + 3:.1f}" text-anchor="end">{gy:,.0f}</text>'
    for x, y, label, color in points:
        out += f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="6" fill="{color}" fill-opacity=".9"/><text x="{sx(x) + 8:.1f}" y="{sy(y) - 6:.1f}" class="lbl">{short(label)}</text>'
    out += f'<text x="{(L + W - R) / 2}" y="{H - 6}" text-anchor="middle" class="ax">{escape(xlabel)}</text>'
    out += f'<text transform="translate(14 {(T + H - B) / 2}) rotate(-90)" text-anchor="middle" class="ax">{escape(ylabel)}</text>'
    return out + "</svg>"


def heatmap(names, matrix):
    out = '<table class="heat"><tr><th></th>' + "".join(f"<th>{n}</th>" for n in names) + "</tr>"
    for n, row in zip(names, matrix):
        out += f"<tr><th>{n}</th>"
        for v in row:
            if v is None:
                out += "<td>-</td>"
            else:
                bg = f"rgba(255,77,109,{abs(v):.2f})" if v >= 0 else f"rgba(0,194,255,{abs(v):.2f})"
                out += f'<td style="background:{bg}">{v:.2f}</td>'
        out += "</tr>"
    return out + "</table>"


by_runs = sorted(players, key=lambda r: r["runs"] or 0, reverse=True)
by_hund = sorted(players, key=lambda r: r["hundreds"] or 0, reverse=True)
charts = [
    ("Total runs by player", "Bar colour shows the role: green = batter, red = bowler, gold = all-rounder.",
     hbar([(r["player"], [r["runs"]]) for r in by_runs], [[ROLE_COLOR.get(r["role"], PURPLE) for r in by_runs]])),
    ("Players by role", "Role is decided in build_data.py: 100+ wickets = bowler, and also 3,000+ runs = all-rounder.",
     hbar([(k, [n]) for k, n in role_count.items()], [[ROLE_COLOR.get(k, PURPLE) for k in role_count]])),
    ("Runs by country", "Total career runs of the players of each country (number of players in brackets).",
     hbar([(f"{k} ({v['players']})", [v["runs"]]) for k, v in sorted(country_stats.items(), key=lambda kv: -kv[1]["runs"])], [PURPLE], full=True)),
    ("Batting average vs strike rate", "Each dot is one player in one format (min 20 innings). Colour = format.",
     scatter([(r["average"], r["strike_rate"], r["player"], FMT_COLOR.get(r["format"], PURPLE)) for r in bat if r["strike_rate"] is not None],
             "Batting average", "Strike rate", list(FMT_COLOR.items()))),
    ("Runs vs wickets", "Pure batters sit bottom-right, pure bowlers top-left, all-rounders in between.",
     scatter([(r["runs"], r["wickets"], r["player"], ROLE_COLOR.get(r["role"], PURPLE)) for r in players if r["runs"] is not None and r["wickets"] is not None],
             "Total runs", "Total wickets", list(ROLE_COLOR.items()))),
    ("Hundreds and fifties", "How often each player turns a start into a big score.",
     hbar([(r["player"], [r["hundreds"], r["fifties"]]) for r in by_hund], [GOLD, BLUE], ["Hundreds", "Fifties"])),
]
heat_cols = [c for c in ["matches", "runs", "wickets", "hundreds", "career_years"]
             if len({r[c] for r in players if r[c] is not None}) > 1]  # jis column mein sab barabar ho, usay chhod do
matrix = [[corr([r[a] for r in players], [r[b] for r in players]) for b in heat_cols] for a in heat_cols]
charts.append(("Correlation between numbers", "Red = rise together, blue = move opposite. With few players, treat these as hints, not proof.",
               heatmap(heat_cols, matrix)))

# ------------------------------------------------------------------ 4b) EDA: role ke hisaab se alag tables
FORMATS = ["Test", "ODI", "T20"]
raw = {p["name"]: p.get("formats") or {} for p in data["players"]}


def three(name, section, key, digits=1, min_key=None, min_val=0):
    """Test / ODI / T20 ki value ek cell mein: '46.9 / 57.9 / 42.5'. Kam data ho to '-'."""
    out = []
    for f in FORMATS:
        sec = (raw[name].get(f) or {}).get(section) or {}
        v = to_num(sec.get(key))
        ok = v is not None and (min_key is None or (to_num(sec.get(min_key)) or 0) >= min_val)
        out.append(f"{v:.{digits}f}" if ok else "-")
    return " / ".join(out)


def tab(headers, rows):
    h = "".join(f"<th>{escape(x)}</th>" for x in headers)
    b = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="tbl"><tr>{h}</tr>{b}</table></div>'


def wins(name, section, key, label, best_high=True, min_key=None, min_val=0, who=None):
    """Is group mein kis ka (format, value) sabse achha hai."""
    best = None
    for p in who:
        for f in FORMATS:
            sec = (raw[p["player"]].get(f) or {}).get(section) or {}
            v = to_num(sec.get(key))
            if v is None or (min_key and (to_num(sec.get(min_key)) or 0) < min_val):
                continue
            if best is None or (v > best[0] if best_high else v < best[0]):
                best = (v, p["player"], f)
    return f"{label}: <b>{escape(best[1])}</b> in {best[2]} ({best[0]:.2f})" if best else None


role_cards = []
ROLE_INFO = [
    ("Batter", "Batters", "Judged by runs, batting average and strike rate."),
    ("All-rounder", "All-rounders", "Judged by both batting and bowling numbers."),
    ("Bowler", "Bowlers", "Judged by wickets, economy and bowling average."),
]
for role, title, how in ROLE_INFO:
    grp = [r for r in players if r["role"] == role]
    if not grp:
        continue
    grp = sorted(grp, key=lambda r: (r["wickets"] or 0) if role == "Bowler" else (r["runs"] or 0), reverse=True)
    if role == "Batter":
        table = tab(["Player", "Country", "Matches", "Runs", "100s", "50s", "Batting avg (Test / ODI / T20)", "Strike rate (Test / ODI / T20)"],
                    [[r["player"], r["country"], f"{r['matches']:,}", f"{r['runs']:,}", r["hundreds"], r["fifties"],
                      three(r["player"], "batting", "average", 1, "innings", 20), three(r["player"], "batting", "strike_rate", 1, "innings", 20)] for r in grp])
        facts = [wins(0, "batting", "average", "Best average", True, "innings", 20, grp), wins(0, "batting", "strike_rate", "Fastest scorer", True, "innings", 20, grp)]
    elif role == "Bowler":
        table = tab(["Player", "Country", "Matches", "Wickets", "5-wicket hauls", "Economy (Test / ODI / T20)", "Bowling avg (Test / ODI / T20)"],
                    [[r["player"], r["country"], f"{r['matches']:,}", f"{r['wickets']:,}",
                      sum(to_num(((raw[r["player"]].get(f) or {}).get("bowling") or {}).get("five_wickets")) or 0 for f in FORMATS),
                      three(r["player"], "bowling", "economy", 2, "wickets", 20), three(r["player"], "bowling", "average", 1, "wickets", 20)] for r in grp])
        facts = [wins(0, "bowling", "economy", "Most economical (min 20 wickets)", False, "wickets", 20, grp),
                 wins(0, "bowling", "average", "Best bowling average (min 20 wickets)", False, "wickets", 20, grp)]
    else:
        table = tab(["Player", "Country", "Runs", "Wickets", "Batting avg (Test / ODI / T20)", "Bowling avg (Test / ODI / T20)", "Economy (Test / ODI / T20)"],
                    [[r["player"], r["country"], f"{r['runs']:,}", f"{r['wickets']:,}", three(r["player"], "batting", "average", 1, "innings", 20),
                      three(r["player"], "bowling", "average", 1, "wickets", 20), three(r["player"], "bowling", "economy", 2, "wickets", 20)] for r in grp])
        facts = [wins(0, "batting", "average", "Best batting average", True, "innings", 20, grp), wins(0, "bowling", "average", "Best bowling average", False, "wickets", 20, grp)]
    facts = [x for x in facts if x]
    print(f"\n{title.upper()} ({len(grp)}):")
    for r in grp:
        print(f"  {r['player']:18s}{r['country']:14s}runs {r['runs'] or 0:>7,}  wkts {r['wickets'] or 0:>4,}")
    for x in facts:
        print("  -", x.replace("<b>", "").replace("</b>", ""))
    role_cards.append(f'<div class="role"><h3 style="color:{ROLE_COLOR[role]}">{title} ({len(grp)})</h3><p class="note">{how}</p>{table}'
                      + ("<ul>" + "".join(f"<li>{x}</li>" for x in facts) + "</ul>" if facts else "") + "</div>")

# ------------------------------------------------------------------ 5) HTML report
cards ="".join(f"<figure><h3>{t}</h3>{svg}<figcaption>{why}</figcaption></figure>" for t, why, svg in charts)
head = "".join(f"<th>{c.replace('_', ' ')}</th>" for c in cols)
body = "".join("<tr>" + "".join(f"<td>{'-' if r[c] is None else escape(f'{r[c]:,}' if isinstance(r[c], int) else str(r[c]))}</td>" for c in cols) + "</tr>" for r in players)
html = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cricket Stars - EDA report</title><style>
body{margin:0;font-family:"Segoe UI",system-ui,Arial,sans-serif;background:#070b1a;color:#eef2ff;padding:0 16px 40px}
h1{text-align:center;font-size:clamp(2rem,6vw,3.2rem);margin:40px 0 4px;background:linear-gradient(90deg,#ffd23f,#ff4d6d,#7c4dff);-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{text-align:center;color:#9aa6c7;margin-bottom:26px}
section{max-width:1100px;margin:0 auto 26px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);border-radius:20px;padding:22px}
h2{margin:0 0 12px;color:#ffd23f}li{margin:8px 0;line-height:1.5}
.steps{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.step{background:rgba(0,0,0,.25);border-radius:14px;padding:14px}.step b{color:#2ee59d}
.charts{display:grid;gap:18px;grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr))}
figure{margin:0;background:rgba(0,0,0,.22);border-radius:16px;padding:14px}figure h3{margin:0 0 8px;font-size:1.05rem}
figcaption{color:#9aa6c7;font-size:.82rem;margin-top:8px}
svg{width:100%;height:auto}svg text{fill:#9aa6c7;font-size:11px}svg .lbl{font-size:10px}svg .ax{fill:#eef2ff;font-size:12px}svg .grid{stroke:rgba(255,255,255,.1)}
.heat{border-collapse:collapse;width:100%;table-layout:fixed;font-size:.78rem}.heat th{color:#ffd23f;padding:6px 2px;font-weight:600;word-break:break-word}.heat td{text-align:center;padding:9px 4px;border:2px solid #0e1530;border-radius:4px}
.scroll{overflow-x:auto}.tbl{border-collapse:collapse;width:100%;font-size:.85rem}
.tbl th{color:#ffd23f;text-align:left;padding:8px;border-bottom:1px solid rgba(255,255,255,.2);text-transform:capitalize}.tbl td{padding:7px 8px;border-bottom:1px dashed rgba(255,255,255,.12)}
.role{margin:18px 0}.role h3{margin:0 0 4px}.gloss{background:rgba(0,0,0,.25);border-radius:12px;padding:12px;font-size:.85rem;color:#c9d3f0;line-height:1.6}a{color:#00c2ff}.note{color:#9aa6c7;font-size:.85rem}
</style></head><body>
<h1>EDA REPORT</h1><p class="sub">Cricket Stars &middot; __N__ players &middot; data updated __UPDATED__ &middot; <a href="/">back to the players</a></p>
<section><h2>How the data was prepared (ETL)</h2><div class="steps">
<div class="step"><b>Extract</b><br>build_data.py asks the OpenCricket API for each player's profile.</div>
<div class="step"><b>Transform</b><br>Totals and roles are calculated; missing values are marked and numbers checked.</div>
<div class="step"><b>Load</b><br>Saved to players.json (website) and players_clean.csv (analysis).</div></div></section>
<section><h2>Key findings</h2><ul>__INSIGHTS__</ul>
<p class="note">Small sample: __N__ players, chosen by hand. These findings describe this group, not all cricketers.</p></section>
<section><h2>Role-wise reports</h2>
<div class="gloss"><b>Average</b> = runs per dismissal (higher is better for batters). <b>Strike rate</b> = runs per 100 balls. <b>Economy</b> = runs given per over (lower is better). <b>Bowling average</b> = runs given per wicket (lower is better). A dash (-) means too little data (under 20 innings or wickets).</div>
__ROLES__</section>
<section><h2>Charts</h2><div class="charts">__CARDS__</div></section>
<section><h2>Clean data table</h2><div class="scroll"><table class="tbl"><tr>__HEAD__</tr>__BODY__</table></div>
<p class="note">Data: OpenCricket API (ball-by-ball data from Cricsheet, ODC-By 1.0), counted from records since 2001.</p></section>
</body></html>"""
for key, val in {"__N__": str(len(players)), "__UPDATED__": escape(data.get("updated", "")), "__INSIGHTS__": "".join(f"<li>{i}</li>" for i in insights),
                 "__CARDS__": cards, "__ROLES__": "".join(role_cards), "__HEAD__": head, "__BODY__": body}.items():
    html = html.replace(key, val)
with open(os.path.join(BASE_DIR, "eda_report.html"), "w", encoding="utf-8") as f:
    f.write(html)
print("\nKhatam! eda_report.html aur players_clean.csv ban gayi.")
print("eda_report.html ko double-click karke browser mein kholo.")