"""Exploration (10) : messages Ogimet de la bouée Gascogne (BUOY et SHIP) et direction des vagues."""
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"


def get(u):
    print(f"\n===== {u}")
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=120) as r:
            b = r.read().decode("utf-8", "replace")
        print(f"[{len(b)} car.]")
        return b
    except urllib.error.HTTPError as e:
        print("ERREUR", e.code, e.read()[:300].decode("utf-8", "replace"))
    except Exception as e:
        print("ERREUR", str(e)[:300])
    return ""


def main():
    now = datetime.now(timezone.utc)
    b, e = (now - timedelta(hours=4)).strftime("%Y%m%d%H00"), now.strftime("%Y%m%d%H59")
    print(get(f"https://www.ogimet.com/cgi-bin/getbuoy?block=62001&begin={b}&end={e}"))
    for u in (f"https://www.ogimet.com/cgi-bin/getship?ship=62001&begin={b}&end={e}",
              f"https://www.ogimet.com/cgi-bin/getbuoy?block=62001&begin={b}&end={e}&lang=en&bufr=yes",
              f"https://www.ogimet.com/cgi-bin/getbufr?block=62001&begin={b}&end={e}",
              f"https://www.ogimet.com/cgi-bin/getsynop?block=62001&begin={b}&end={e}",
              f"https://www.ogimet.com/cgi-bin/getbuoy?block=62&begin={b}&end={e}"):
        print(get(u)[:1500])
    # fichier Météo-France : taille et fraîcheur
    req = urllib.request.Request("https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/BOUEES/marine_2026.csv.gz", method="HEAD", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        print("marine_2026 :", r.headers.get("Content-Length"), "octets, modifié", r.headers.get("Last-Modified"))


if __name__ == "__main__":
    main()
