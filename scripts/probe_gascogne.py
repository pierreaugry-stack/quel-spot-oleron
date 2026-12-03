"""Exploration (3) : trouver la bouée Gascogne (6200001) dans Copernicus Marine in situ."""
import re
import urllib.request

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"


def get(u):
    print(f"\n===== {u}")
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=90) as r:
            b = r.read().decode("utf-8", "replace")
        print(f"[{len(b)} car.]")
        return b
    except Exception as e:
        print("ERREUR", str(e)[:300])
        return ""


def main():
    for p in ("INSITU_IBI_PHYBGCWAV_DISCRETE_MYNRT_013_033", "INSITU_GLO_PHYBGCWAV_DISCRETE_MYNRT_013_030"):
        b = get(f"https://stac.marine.copernicus.eu/metadata/{p}/product.stac.json")
        print(b[:1500])
        for href in sorted(set(re.findall(r'"href"\s*:\s*"([^"]+)"', b)))[:40]:
            print("  href", href)
    for n in range(1, 15):
        b = get(f"https://s3.waw3-1.cloudferro.com/mdl-native-{n:02d}/?list-type=2&delimiter=/&max-keys=200&prefix=native/")
        ins = re.findall(r"<Prefix>(native/INSITU[^<]*)</Prefix>", b)
        print("  INSITU :", ins)
        for pre in ins:
            if "IBI" in pre or "GLO" in pre:
                b2 = get(f"https://s3.waw3-1.cloudferro.com/mdl-native-{n:02d}/?list-type=2&delimiter=/&max-keys=50&prefix={pre}")
                subs = re.findall(r"<Prefix>([^<]*)</Prefix>", b2)
                print("  sous-dossiers :", subs)
                for s in subs[1:3]:
                    b3 = get(f"https://s3.waw3-1.cloudferro.com/mdl-native-{n:02d}/?list-type=2&delimiter=/&max-keys=50&prefix={s}")
                    print("   ", re.findall(r"<Prefix>([^<]*)</Prefix>", b3)[:20])
                    b4 = get(f"https://s3.waw3-1.cloudferro.com/mdl-native-{n:02d}/?list-type=2&max-keys=10&prefix={s}latest/")
                    print("   ", re.findall(r"<Key>([^<]*)</Key>", b4)[:5])
                    hits = get(f"https://s3.waw3-1.cloudferro.com/mdl-native-{n:02d}/?list-type=2&max-keys=1000&prefix={s}monthly/MO/")
                    print("    MO 6200001 :", [k for k in re.findall(r"<Key>([^<]*)</Key>", hits) if "6200001" in k][:5])


if __name__ == "__main__":
    main()
