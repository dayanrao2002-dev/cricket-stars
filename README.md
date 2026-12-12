# Cricket Stars

A small Python (Flask) website that shows 10 international cricket players with their career numbers,
plus an EDA report with charts.

- **Data:** OpenCricket API (ball-by-ball data from Cricsheet, ODC-By 1.0)
- **Backend:** Python + Flask
- **Frontend:** HTML + CSS + a little JavaScript (search, filters, details popup)
- **EDA:** plain Python (no pandas or matplotlib), charts drawn as SVG

## How it works (ETL + EDA)

1. **Extract + Transform + Load:** `build_data.py` asks the API for the players, calculates totals and roles,
   and saves `players.json` (run once, needs an API key).
2. **EDA:** `eda.py` reads `players.json`, checks missing values, finds the key facts, draws charts and writes
   `eda_report.html` and `players_clean.csv`.
3. **Display:** `app.py` shows the website (`/`) and the report (`/eda`). No API key is needed to run it.

## Run it

```
pip install flask
python build_data.py   # once, paste your API key when asked (it is never saved)
python eda.py
python app.py
```

Then open http://127.0.0.1:5000

## Size

Flask is about 3 MB. Nothing else is installed.
