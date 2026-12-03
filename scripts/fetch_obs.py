"""Récupère les mesures des bouées Candhis (Cerema) et les écrit dans data/obs.json.

Candhis n'a pas d'API publique et ses pages ne sont pas lisibles depuis un navigateur
d'un autre site : ce script tourne dans GitHub Actions (toutes les 30 min) et publie
le résultat à côté de la page. Une seule requête par bouée et par passage.
"""
import base64
import csv
import gzip
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _last_sunday(year: int, month: int) -> datetime:
    d = datetime(year, month + 1, 1) - timedelta(days=1) if month < 12 else datetime(year, 12, 31)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def paris_to_utc(local: datetime) -> datetime:
    """Heure de Paris -> UTC (heure d'été du dernier dimanche de mars au dernier d'octobre)."""
    start = _last_sunday(local.year, 3).replace(hour=2)
    end = _last_sunday(local.year, 10).replace(hour=3)
    offset = 2 if start <= local < end else 1
    return (local - timedelta(hours=offset)).replace(tzinfo=timezone.utc)
# Positions officielles (page « cartes » de Candhis). 01704 est muette depuis le 18/04/2026 :
# gardée pour reprendre automatiquement si elle revient.
BUOYS = [
    {"id": "01704", "name": "Oléron Large", "lat": 45.9163, "lon": -1.8336, "depth": 50},
    {"id": "08504", "name": "Île d'Yeu Nord", "lat": 46.8332, "lon": -2.2950, "depth": 9},
    {"id": "08505", "name": "Noirmoutier", "lat": 46.9238, "lon": -2.4679, "depth": 18},
    {"id": "01705", "name": "Royan", "lat": 45.6100, "lon": -1.0317, "depth": 14},
    {"id": "03302", "name": "Cap Ferret", "lat": 44.6525, "lon": -1.4467, "depth": 54},
]
FIELDS = {
    "H1/3 (m)": "hs",
    "Hmax (m)": "hmax",
    "Th1/3 (s)": "th",
    "T. au pic (s)": "tp",
    "Dir. au pic (°)": "dir",
    "Temp. mer (°C)": "sst",
}
UA = "Mozilla/5.0 (compatible; quel-spot-oleron/2.0; +https://github.com/)"


def fetch(code: str) -> str:
    q = base64.b64encode(f"camp={code}".encode()).decode()
    req = urllib.request.Request(
        f"https://candhis.cerema.fr/_public_/campagne.php?{q}", headers={"User-Agent": UA}
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def parse(html: str) -> list:
    rows = {}
    for m in re.finditer(r"arrDataPHP\[\d+\]\s*=\s*eval\('(\[.*?\])'\);", html, re.S):
        raw = m.group(1)
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        for point in data:
            if len(point) < 3:
                continue
            label_html = point[2] if isinstance(point[2], str) else ""
            lab = re.search(r"<b>([^<]+)</b>", label_html.replace("\\/", "/"))
            if not lab:
                continue
            key = FIELDS.get(lab.group(1).replace("\\/", "/").strip())
            if not key:
                continue
            t = paris_to_utc(datetime.strptime(point[0], "%Y-%m-%d %H:%M")).strftime("%Y-%m-%dT%H:%M:%SZ")
            rows.setdefault(t, {"t": t})[key] = point[1]
            # Hmax est dans la même série que H1/3 (colonnes 3 et 4)
            if key == "hs" and len(point) >= 5 and isinstance(point[3], (int, float)):
                rows[t]["hmax"] = point[3]
    return sorted(rows.values(), key=lambda r: r["t"])


# Anémomètres Météo-France (API « Données d'observation », clé dans le secret MF_API_KEY).
MF_STATIONS = [
    {"id": "17323001", "name": "Chassiron", "lat": 46.0468, "lon": -1.4117},
    {"id": "17318001", "name": "Phare des Baleines", "lat": 46.2430, "lon": -1.5617},
    {"id": "17300009", "name": "La Rochelle – Île de Ré", "lat": 46.1780, "lon": -1.1932},
    {"id": "17306004", "name": "Royan – Médis", "lat": 45.6330, "lon": -0.9747},
]
# « Package Observations » : 24 h de mesures 6 min pour tout le département en une requête.
MF_URL = "https://public-api.meteofrance.fr/public/DPPaquetObs/v1/paquet/infrahoraire-6m?id-departement=17&format=json"
# « Données d'observation » : dernière mesure d'une station (repli si le paquet n'est pas souscrit).
MF_STATION_URL = "https://public-api.meteofrance.fr/public/DPObs/v1/station/infrahoraire-6m?id_station={id}&format=json"


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def kelvin(x):
    """Météo-France donne les températures en kelvins."""
    return None if x is None else round(x - 273.15, 1) if x > 150 else x


def fetch_mf(key: str) -> list:
    """24 h d'observations toutes les 6 min pour la Charente-Maritime (une seule requête)."""
    def get(url):
        req = urllib.request.Request(url, headers={"apikey": key, "accept": "*/*", "User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
        return data if isinstance(data, list) else [data]

    def attempt(label, url):
        try:
            rows = get(url)
            print(f"{label} : OK ({len(rows)} lignes)")
            return rows
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300].replace(key, "***")
            print(f"{label} : erreur {e.code} {body}")
            return None

    api = "https://public-api.meteofrance.fr/public/DPPaquetObs/v2"
    rows = attempt("Package département", f"{api}/paquet/stations/infrahoraire-6m?id-departement=17&format=json")
    if not rows:
        rows = []
        for st in MF_STATIONS:
            r = None
            for p in ("id_station", "id-station"):
                r = attempt(f"Package station {st['id']} {p}", f"{api}/paquet/infrahoraire-6m?{p}={st['id']}&format=json")
                if r:
                    break
            rows += r or []
            if r and all(any(str(x.get("geo_id_insee")) == s["id"] for x in r) for s in MF_STATIONS):
                break  # la réponse contient déjà toutes les stations voulues
    if rows:
        print("Champs Météo-France :", ",".join(sorted(rows[0].keys())))
    if not rows:
        rows = []
        for st in MF_STATIONS:
            r = attempt(f"Données d'observation {st['id']}", MF_STATION_URL.format(id=st["id"]))
            rows += r or []
        if not rows:
            raise RuntimeError("aucune réponse exploitable de Météo-France")
    out = []
    for st in MF_STATIONS:
        series = []
        for row in rows:
            if str(row.get("geo_id_insee")) != st["id"]:
                continue
            ff, dd = num(row.get("ff")), num(row.get("dd"))
            gust = next((num(row.get(f)) for f in ("raf10", "fxi10", "fxi") if num(row.get(f)) is not None), None)
            t = row.get("validity_time") or row.get("reference_time")
            if t is None or ff is None:
                continue
            series.append({"t": t[:19] + "Z" if not t.endswith("Z") else t,
                           "v": round(ff * 3.6, 1), "g": None if gust is None else round(gust * 3.6, 1),
                           "d": dd, "temp": kelvin(num(row.get("t")))})
        series = sorted({r["t"]: r for r in series}.values(), key=lambda r: r["t"])
        out.append(dict(st, series=series[-240:]))
    return out


# Bouée hauturière Météo-France « Gascogne » (OMM 62001), au large du golfe : la houle qui arrive
# sur Oléron y passe 6 à 10 h plus tôt.
# - temps réel : messages BUOY (FM 18) relayés par Ogimet, une mesure par heure, quelques minutes
#   après l'heure ; ils donnent hauteur, période moyenne, vent, températures, mais pas la direction ;
# - direction des vagues : fichier annuel Météo-France (data.gouv), mis à jour une fois par jour.
GASCOGNE = {"id": "62001", "name": "Gascogne", "lat": 45.23, "lon": -5.02, "depth": None, "net": "mf"}
OGIMET_URL = "https://www.ogimet.com/cgi-bin/getbuoy?block=62001&begin={b}&end={e}"
MF_BUOY_URL = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/BOUEES/marine_{y}.csv.gz"
MF_BUOY_CACHE_H = 6  # le fichier annuel ne change qu'une fois par jour


def get_text(url: str, timeout: int = 60) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        data = r.read()
    return (gzip.decompress(data) if url.endswith(".gz") else data).decode("utf-8", "replace")


def decode_buoy(msg: str) -> dict:
    """Décode un message BUOY (FM 18) : sections 1 (air) et 2 (mer). Champs absents = None."""
    g = msg.replace("=", " ").split()
    if len(g) < 6 or g[0] != "ZZYY":
        return {}
    knots = g[3][-1:] in ("3", "4")  # iw : 3/4 = nœuds, 0/1 (ou absent) = m/s
    out, sec = {}, 0
    for x in g[6:]:
        if len(x) != 5:
            continue
        if x.startswith("111"):
            sec = 1; continue
        if x.startswith("222"):
            sec = 2; continue
        if x[:3] in ("333", "444", "555", "888") or x.startswith("666"):
            sec = 3; continue
        if "/" in x:
            continue
        if sec == 1:
            if x[0] == "0":
                dd, ff = int(x[1:3]) * 10, int(x[3:5])
                out["wd"], out["ws"] = (None if dd == 990 else dd), round(ff * (1.852 if knots else 3.6), 1)
            elif x[0] == "1" and x[1] in "01":
                out["air"] = (-1 if x[1] == "1" else 1) * int(x[2:]) / 10
            elif x[0] == "4" and x[1] in "09":
                p = int(x[1:]) / 10
                out["pmer"] = p + (1000 if p < 100 else 0)
        elif sec == 2:
            if x[0] == "0" and x[1] in "01":
                out["sst"] = (-1 if x[1] == "1" else 1) * int(x[2:]) / 10
            elif x[:2] == "20":
                out["tm"] = int(x[2:]) / 10
            elif x[:2] == "21":
                out["hs"] = int(x[2:]) / 10
            elif x[0] == "1":
                out.setdefault("tm", float(int(x[1:3])))
                out.setdefault("hs", int(x[3:5]) * 0.5)
    # 1PPHH (arrondi) précède 20PPP / 21HHH (au dixième) : setdefault garde les valeurs précises
    return out


def parse_ogimet(text: str) -> list:
    rows = []
    for line in text.splitlines():
        parts = line.split(",", 8)
        if len(parts) < 9 or parts[2].strip() != "62001":
            continue
        try:
            t = datetime(*map(int, parts[3:8]), tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue
        d = decode_buoy(parts[8])
        if d.get("hs") is not None:
            rows.append({"t": t, **d})
    return rows


def parse_mf_buoys(text: str, wmo: str = "6200001") -> list:
    """Lignes de la bouée dans le fichier annuel Météo-France (températures en kelvins, vent en m/s)."""
    out = []
    for r in csv.DictReader(io.StringIO(text), delimiter=";"):
        if (r.get("geo_id_wmo") or "").strip() != wmo:
            continue
        t = (r.get("validity_time") or "").strip()
        k = lambda f: None if num(r.get(f)) is None else round(num(r.get(f)) - 273.15, 1)
        ff = num(r.get("ff"))
        out.append({"t": t, "hs": num(r.get("haut_vag")), "tm": num(r.get("per_moy_vag")), "dir": num(r.get("dir_vag")),
                    "ws": None if ff is None else round(ff * 3.6, 1), "wd": num(r.get("dd")), "air": k("t"), "sst": k("tmer")})
    return out


def fetch_gascogne(cache: Path, days: int = 8) -> dict:
    now = datetime.now(timezone.utc)
    entry = dict(GASCOGNE, series=[], error=None, dirNote=None)
    # 1. fichier Météo-France (direction), gardé MF_BUOY_CACHE_H heures
    mf = []
    try:
        c = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else None
        if c and (now - datetime.fromisoformat(c["fetched"].replace("Z", "+00:00"))).total_seconds() < MF_BUOY_CACHE_H * 3600:
            mf = c["rows"]
        else:
            years = sorted({now.year, (now - timedelta(days=days)).year})
            for y in years:
                mf += parse_mf_buoys(get_text(MF_BUOY_URL.format(y=y), 180))
            since = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
            mf = [r for r in mf if r["t"] >= since]
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps({"fetched": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": mf}, separators=(",", ":")), encoding="utf-8")
    except Exception as e:
        entry["dirNote"] = "fichier Météo-France indisponible : " + str(e)[:120]
    # 2. temps réel Ogimet
    live = []
    try:
        b = (now - timedelta(days=days)).strftime("%Y%m%d%H00")
        live = parse_ogimet(get_text(OGIMET_URL.format(b=b, e=now.strftime("%Y%m%d%H59")), 60))
    except Exception as e:
        entry["error"] = "Ogimet : " + str(e)[:150]
    rows = {r["t"]: dict(r) for r in mf}
    for r in live:  # le message temps réel fait foi ; la direction vient du fichier Météo-France
        base = rows.get(r["t"], {})
        rows[r["t"]] = {**base, **{k: v for k, v in r.items() if v is not None}}
    entry["series"] = sorted(({k: v for k, v in r.items() if v is not None} for r in rows.values()), key=lambda r: r["t"])
    print(f"Gascogne : {len(live)} messages Ogimet, {len(mf)} lignes Météo-France, {sum('dir' in r for r in entry['series'])} avec direction")
    return entry


def main(out: Path) -> int:
    result = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "buoys": [], "stations": [], "stationsNote": None}
    key = os.environ.get("MF_API_KEY", "").strip()
    if key:
        try:
            result["stations"] = fetch_mf(key)
            print(f"Météo-France : {sum(bool(s['series']) for s in result['stations'])}/{len(MF_STATIONS)} stations")
        except urllib.error.HTTPError as e:
            result["stationsNote"] = f"API Météo-France : erreur {e.code}"
            print(result["stationsNote"])
        except Exception as e:
            result["stationsNote"] = "API Météo-France injoignable"
            print(result["stationsNote"], str(e)[:200])
    else:
        result["stationsNote"] = "Clé Météo-France absente"
    ok = 0
    for b in BUOYS:
        entry = dict(b, series=[], error=None)
        try:
            entry["series"] = parse(fetch(b["id"]))[-400:]
            ok += bool(entry["series"])
        except Exception as e:  # une bouée en panne ne bloque pas les autres
            entry["error"] = str(e)[:200]
        result["buoys"].append(entry)
    g = fetch_gascogne(out.parent / "gascogne_mf.json")
    ok += bool(g["series"])
    result["buoys"].append(g)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{ok}/{len(BUOYS) + 1} bouées avec des données -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "data/obs.json")))
