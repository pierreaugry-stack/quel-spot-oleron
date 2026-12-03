"""Vérification : données brutes Météo-France de la station Chassiron (17323001)."""
import json
import os
import urllib.request

KEY = os.environ["MF_API_KEY"].strip()
API = "https://public-api.meteofrance.fr/public/DPPaquetObs/v2"


def get(path):
    req = urllib.request.Request(API + path, headers={"apikey": KEY, "accept": "*/*", "User-Agent": "quel-spot-oleron/verif"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read().decode("utf-8", "replace")


lst = get("/liste-stations")
print(lst.splitlines()[0])
print([l for l in lst.splitlines() if l.startswith("17323001") or "CHASSIRON" in l.upper()])
rows = json.loads(get("/paquet/infrahoraire-6m?id_station=17323001&format=json"))
rows = [r for r in rows if str(r.get("geo_id_insee")) == "17323001"]
rows.sort(key=lambda r: r["validity_time"])
for r in rows[-6:]:
    print(r["validity_time"], "ff", r.get("ff"), "m/s =", None if r.get("ff") is None else round(r["ff"] * 3.6, 1), "km/h · raf10", r.get("raf10"), "· dd", r.get("dd"), "· t", r.get("t"))
