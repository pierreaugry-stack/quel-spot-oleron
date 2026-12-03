"""Exploration (7) : contenu du fichier Météo-France des bouées et autres fichiers du dossier."""
import csv
import gzip
import io
import re
import urllib.request
from datetime import datetime, timezone

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"
S3 = "https://meteofrance.s3.sbg.io.cloud.ovh.net"


def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=180) as r:
        return r.read()


def main():
    print("maintenant", datetime.now(timezone.utc).isoformat())
    x = get(f"{S3}/?prefix=data/OBS/BOUEES/&max-keys=200").decode()
    print(re.findall(r"<Key>([^<]*)</Key>.*?<LastModified>([^<]*)</LastModified>.*?<Size>(\d+)", x, re.S))
    x = get(f"{S3}/?prefix=data/OBS/&delimiter=/&max-keys=200").decode()
    print(re.findall(r"<Prefix>([^<]*)</Prefix>", x))
    raw = gzip.decompress(get(f"{S3}/data/OBS/BOUEES/marine_2026.csv.gz")).decode("utf-8", "replace")
    lines = raw.splitlines()
    print(len(lines), "lignes ; en-tête :", lines[0])
    sep = ";" if lines[0].count(";") > lines[0].count(",") else ","
    rows = list(csv.DictReader(io.StringIO(raw), delimiter=sep))
    ids = {}
    for r in rows:
        k = tuple(r.get(c) for c in list(r.keys())[:2])
        ids[k] = ids.get(k, 0) + 1
    print("plateformes :", sorted(ids.items())[:60])
    g = [r for r in rows if any("62001" in (v or "") or "GASCOGNE" in (v or "").upper() for v in r.values())]
    print(len(g), "lignes Gascogne")
    for r in g[-4:]:
        print({k: v for k, v in r.items() if v not in ("", None)})


if __name__ == "__main__":
    main()
