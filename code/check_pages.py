import re, sys, time
import requests

sys.path.insert(0, "code")
from extract import extract_all, HEADERS, SITES

raw = extract_all()
for brand, base in SITES.items():
    for p in [x for x in raw if x["brand"] == brand][:5]:
        url = f"{base}/products/{p['handle']}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
        except requests.RequestException as e:
            print(brand, p["handle"], "ERROR", e)
            continue
        text = re.sub(r"<[^>]+>", " ", r.text)
        text = re.sub(r"\s+", " ", text)
        hits = [m.start() for m in re.finditer(r"ingredients?\s*:?", text, re.I)]
        print(brand, p["handle"], r.status_code, "mentions:", len(hits))
        for i in hits[:2]:
            print("    ", text[i:i + 160])
        time.sleep(1)