"""Exploration (2) : bouée Météo-France Gascogne (OMM 62001, Copernicus 6200001)."""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"
S3 = "https://s3.waw3-1.cloudferro.com/mdl-native-12/native/INSITU_IBI_PHYBGCWAV_DISCRETE_MYNRT_013_033"


def get(u, n=3000):
    print(f"\n===== {u}")
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=90) as r:
            b = r.read()
        print(f"[{len(b)} octets]")
        return b
    except Exception as e:
        print("ERREUR", str(e)[:300])
        return None


def show(b, n=3000):
    if b:
        print(b[:n].decode("utf-8", "replace"))


def main():
    for q in ("6200001", "Gascogne", "VHM0"):
        b = get(f"https://erddap.emodnet-physics.eu/erddap/search/index.json?page=1&itemsPerPage=40&searchFor={q}")
        if b:
            for row in json.loads(b)["table"]["rows"]:
                print("-", row[-1], "|", row[6][:90])
    # Copernicus Marine in situ : seaux S3 publics (lecture anonyme)
    for prefix in ("", "/cmems_obs-ins_ibi_phybgcwav_mynrt_na_irr_202311", "/cmems_obs-ins_ibi_phybgcwav_mynrt_na_irr_202311/latest"):
        show(get(f"{S3}{prefix}/?list-type=2&delimiter=/&max-keys=50" if False else
                 f"https://s3.waw3-1.cloudferro.com/mdl-native-12/?list-type=2&delimiter=/&max-keys=60&prefix=native/INSITU_IBI_PHYBGCWAV_DISCRETE_MYNRT_013_033{prefix}/"), 4000)
    d = datetime.now(timezone.utc)
    for k in range(2):
        day = (d - timedelta(days=k)).strftime("%Y%m%d")
        show(get(f"https://s3.waw3-1.cloudferro.com/mdl-native-12/?list-type=2&max-keys=20&prefix=native/INSITU_IBI_PHYBGCWAV_DISCRETE_MYNRT_013_033/cmems_obs-ins_ibi_phybgcwav_mynrt_na_irr_202311/latest/{day}/IR_LATEST_TS_MO_6200001"), 4000)
    show(get("https://s3.waw3-1.cloudferro.com/mdl-native-12/?list-type=2&max-keys=5&prefix=native/INSITU_IBI_PHYBGCWAV_DISCRETE_MYNRT_013_033/cmems_obs-ins_ibi_phybgcwav_mynrt_na_irr_202311/monthly/MO/"), 3000)


if __name__ == "__main__":
    main()
