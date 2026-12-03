"""Exploration : où lire les mesures de la bouée Météo-France Gascogne (OMM 62001) ?"""
import json
import urllib.request

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"
URLS = [
    "https://www.ndbc.noaa.gov/data/realtime2/62001.txt",
    "https://www.ndbc.noaa.gov/data/realtime2/62001.spec",
    "https://www.ndbc.noaa.gov/data/latest_obs/62001.txt",
    "https://erddap.emodnet-physics.eu/erddap/search/index.json?page=1&itemsPerPage=20&searchFor=62001",
    "https://erddap.ifremer.fr/erddap/search/index.json?page=1&itemsPerPage=20&searchFor=62001",
    "https://www.data.gouv.fr/api/1/datasets/?q=bou%C3%A9es%20m%C3%A9t%C3%A9o-france&page_size=8",
    "https://www.data.gouv.fr/api/1/datasets/?q=observations%20marines%20bouees&page_size=8",
]


def main():
    for u in URLS:
        print(f"\n===== {u}")
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = r.read().decode("utf-8", "replace")
        except Exception as e:
            print("ERREUR", str(e)[:200])
            continue
        if "data.gouv" in u:
            for d in json.loads(txt).get("data", []):
                print("-", d.get("title"), "|", d.get("page"))
                for res in d.get("resources", [])[:6]:
                    print("    ", res.get("title"), res.get("url"))
        else:
            print(txt[:2500])


if __name__ == "__main__":
    main()
