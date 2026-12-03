"""Exploration (9) : sources quasi temps réel (OSMC/GTS, Ogimet) et fréquence du fichier Météo-France."""
import html
import json
import re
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
    print("maintenant", now.isoformat())
    since = (now - timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(get(f"https://osmc.noaa.gov/erddap/tabledap/OSMC_flattened.csv?platform_code,time,latitude,longitude,wvht,wspd,wdir,sst,dominant_wpd,wwpd&platform_code=%2262001%22&time>={since}")[:2500])
    print(get(f"https://osmc.noaa.gov/erddap/tabledap/OSMC_flattened.csv?platform_code,time,wvht&platform_code=%226200001%22&time>={since}")[:800])
    print(get(f"https://osmc.noaa.gov/erddap/info/OSMC_flattened/index.csv")[:3000])
    b = get(f"https://www.ogimet.com/cgi-bin/getbuoy?block=62001&begin={(now - timedelta(hours=12)):%Y%m%d%H00}&end={now:%Y%m%d%H00}")
    print(b[:1500])
    c = get("https://confluence-meteofrance.atlassian.net/wiki/rest/api/content/888143886?expand=body.storage")
    if c:
        txt = html.unescape(re.sub(r"<[^>]+>", " ", json.loads(c)["body"]["storage"]["value"]))
        i = txt.find("ancrées")
        print(re.sub(r"\s+", " ", txt[max(0, i - 300): i + 1500]))
    # Copernicus IBI : fichier du jour apparu ?
    host, base = "https://s3.waw3-1.cloudferro.com/mdl-native-03", "native/INSITU_IBI_PHYBGCWAV_DISCRETE_MYNRT_013_033/cmems_obs-ins_ibi_phybgcwav_mynrt_na_irr_202311"
    for k in range(2):
        day = (now - timedelta(days=k)).strftime("%Y%m%d")
        x = get(f"{host}/?list-type=2&max-keys=1000&prefix={base}/latest/{day}/")
        print(re.findall(r"<Key>([^<]*6200001[^<]*)</Key>\s*<LastModified>([^<]*)", x))


if __name__ == "__main__":
    main()
