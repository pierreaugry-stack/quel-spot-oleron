"""Exploration (5) : une source plus fraîche pour la bouée Gascogne (Météo-France, data.gouv)."""
import json
import os
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"
KEY = os.environ.get("MF_API_KEY", "").strip()


def get(u, key=False):
    print(f"\n===== {u}")
    h = {"User-Agent": UA, "accept": "*/*"}
    if key:
        h["apikey"] = KEY
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=90) as r:
            b = r.read().decode("utf-8", "replace")
        print(f"[{len(b)} car.]")
        return b
    except urllib.error.HTTPError as e:
        print("ERREUR", e.code, e.read()[:300].decode("utf-8", "replace").replace(KEY, "***") if KEY else "")
    except Exception as e:
        print("ERREUR", str(e)[:300])
    return ""


def main():
    api = "https://public-api.meteofrance.fr/public"
    for u in (f"{api}/DPObs/v1/liste-stations", f"{api}/DPPaquetObs/v2/liste-stations"):
        b = get(u, True)
        lines = b.splitlines()
        print(lines[:2])
        print([l for l in lines if any(s in l.upper() for s in ("GASCOGNE", "62001", "BOUEE", "BOUÉE"))][:20])
    for u in (f"{api}/DPObs/v1/station/horaire?id_station=62001&format=json",
              f"{api}/DPObs/v1/station/infrahoraire-6m?id_station=62001&format=json",
              f"{api}/DPPaquetObs/v2/paquet/horaire?id_station=62001&format=json",
              f"{api}/DPPaquetObs/v2/paquet/stations/horaire?id-departement=99&format=json",
              f"{api}/DPObs/v1/openapi.json", f"{api}/DPPaquetObs/v2/openapi.json"):
        print(get(u, True)[:1500])
    for q in ("bouées", "observations marines", "bouee gascogne", "données marines météo-france"):
        b = get("https://www.data.gouv.fr/api/1/datasets/?page_size=6&q=" + urllib.request.quote(q))
        try:
            for d in json.loads(b).get("data", []):
                print("-", d.get("title"), "|", d.get("organization", {}).get("name"), "|", d.get("page"))
        except ValueError:
            pass
    print(get("https://www.ogimet.com/cgi-bin/getbuoy?block=62001&begin=202612030000&end=202612031200")[:1500])


if __name__ == "__main__":
    main()
