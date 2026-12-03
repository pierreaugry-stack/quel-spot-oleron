"""Exploration (4) : contenu et fraîcheur du fichier Copernicus de la bouée Gascogne (6200001)."""
import re
import urllib.request
from datetime import datetime, timedelta, timezone

import netCDF4
import numpy as np

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"
SRC = [("https://s3.waw3-1.cloudferro.com/mdl-native-01", "native/INSITU_GLO_PHYBGCWAV_DISCRETE_MYNRT_013_030/cmems_obs-ins_glo_phybgcwav_mynrt_na_irr_202311"),
       ("https://s3.waw3-1.cloudferro.com/mdl-native-03", "native/INSITU_IBI_PHYBGCWAV_DISCRETE_MYNRT_013_033/cmems_obs-ins_ibi_phybgcwav_mynrt_na_irr_202311")]


def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=120) as r:
        return r.read()


def main():
    now = datetime.now(timezone.utc)
    print("maintenant", now.isoformat())
    for host, base in SRC:
        keys = []
        for k in range(3):
            day = (now - timedelta(days=k)).strftime("%Y%m%d")
            x = get(f"{host}/?list-type=2&max-keys=1000&prefix={base}/latest/{day}/").decode()
            keys += [m for m in re.findall(r"<Key>([^<]*6200001[^<]*)</Key>", x)]
            lm = re.findall(r"<Key>([^<]*6200001[^<]*)</Key>\s*<LastModified>([^<]*)", x)
            print(day, lm)
        m = get(f"{host}/?list-type=2&max-keys=1000&prefix={base}/monthly/MO/{now:%Y%m}/").decode()
        print("mensuel", re.findall(r"<Key>([^<]*6200001[^<]*)</Key>\s*<LastModified>([^<]*)", m))
        for key in keys[:3]:
            print(f"\n----- {key}")
            b = get(f"{host}/{key}")
            ds = netCDF4.Dataset("mem", memory=b)
            print("attributs :", {a: getattr(ds, a) for a in ("platform_code", "platform_name", "wmo_platform_code", "institution", "last_latitude_observation", "last_longitude_observation") if hasattr(ds, a)})
            print("dimensions :", {k: len(v) for k, v in ds.dimensions.items()})
            t = netCDF4.num2date(ds["TIME"][:], ds["TIME"].units, only_use_cftime_datetimes=False)
            print("temps :", t[0], "->", t[-1], f"({len(t)} pas)")
            for name, v in ds.variables.items():
                if name.endswith("_QC") or name in ("TIME", "LATITUDE", "LONGITUDE", "POSITION_QC", "TIME_QC"):
                    continue
                a = np.ma.filled(np.ma.asarray(v[:], dtype=float), np.nan)
                if a.ndim == 2:
                    a = a[:, 0]
                last = [round(float(x), 2) for x in a[-6:]] if a.ndim == 1 and len(a) == len(t) else a.shape
                print(f"  {name:10s} {getattr(v, 'long_name', '')[:50]:50s} {getattr(v, 'units', '')!s:10s} {last}")


if __name__ == "__main__":
    main()
