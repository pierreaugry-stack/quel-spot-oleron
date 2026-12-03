"""Exploration (8) : la bouée Gascogne est-elle dans le Package Observations (temps réel) ?"""
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"
KEY = os.environ.get("MF_API_KEY", "").strip()
API = "https://public-api.meteofrance.fr/public/DPPaquetObs/v2"


def get(u, key=True):
    print(f"\n===== {u}")
    h = {"User-Agent": UA, "accept": "*/*"}
    if key:
        h["apikey"] = KEY
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=180) as r:
            b = r.read().decode("utf-8", "replace")
        print(f"[{len(b)} car.]")
        return b
    except urllib.error.HTTPError as e:
        print("ERREUR", e.code, e.read()[:400].decode("utf-8", "replace").replace(KEY, "***"))
    except Exception as e:
        print("ERREUR", str(e)[:300])
    return ""


def scan(b):
    try:
        rows = json.loads(b)
    except ValueError:
        print(b[:300]); return
    rows = rows if isinstance(rows, list) else [rows]
    print(len(rows), "lignes ; champs :", sorted(rows[0].keys()) if rows else None)
    g = [r for r in rows if "6200001" in json.dumps(r) or "62001" in str(r.get("geo_id_wmo", "")) or str(r.get("lat", "")).startswith("45.2")]
    print(len(g), "lignes Gascogne ?", g[-2:])
    ids = sorted({str(r.get("geo_id_insee") or r.get("geo_id_wmo")) for r in rows})
    print("ids non départementaux :", [i for i in ids if not re.fullmatch(r"\d{8}", i)][:40])


def main():
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
    d = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    for u in (f"{API}/paquet/horaire?date={d}&format=json", f"{API}/paquet/stations/horaire?date={d}&format=json",
              f"{API}/paquet/horaire?id_station=6200001&format=json", f"{API}/paquet/horaire?id-departement=99&format=json",
              f"{API}/paquet/stations/horaire?id-departement=99&date={d}&format=json"):
        b = get(u)
        if b:
            scan(b)
    c = get("https://confluence-meteofrance.atlassian.net/wiki/rest/api/content/888143886?expand=body.storage", key=False)
    if c:
        txt = re.sub(r"<[^>]+>", " ", json.loads(c)["body"]["storage"]["value"])
        i = txt.lower().find("bouées ancrées")
        print(re.sub(r"\s+", " ", txt[max(0, i - 200): i + 3000]))


if __name__ == "__main__":
    main()
