"""Exploration (6) : jeux de données « bouées » de Météo-France sur data.gouv."""
import json
import urllib.request

UA = "Mozilla/5.0 (compatible; quel-spot-oleron/probe)"


def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=120) as r:
        return r.read()


def main():
    d = json.loads(get("https://www.data.gouv.fr/api/1/datasets/archives-annuelles-des-observations-bouees/"))
    org = d["organization"]["id"]
    print(d["title"], "|", d["description"][:1200])
    for r in d["resources"][:8]:
        print("  ", r["title"], r["url"], r.get("last_modified"))
    seen = set()
    for q in ("bouées", "bouee", "marine", "navires", "observations marines"):
        for x in json.loads(get(f"https://www.data.gouv.fr/api/1/datasets/?organization={org}&page_size=20&q=" + urllib.request.quote(q)))["data"]:
            if x["id"] in seen:
                continue
            seen.add(x["id"])
            print("\n-", x["title"], "|", x["page"], "|", x.get("last_update"))
            print("  ", (x.get("description") or "")[:400].replace("\n", " "))
            for r in sorted(x["resources"], key=lambda r: r.get("last_modified") or "", reverse=True)[:5]:
                print("    ", r["title"], r["url"], r.get("last_modified"), r.get("filesize"))


if __name__ == "__main__":
    main()
