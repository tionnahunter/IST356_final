import re, sys, time
import requests

sys.path.insert(0, "code")
from extract import extract_all, HEADERS, SITES

SKIP = re.compile(r"bundle|kit|set|clone|candle|gift|duo|trio", re.I)
# water/aqua followed by 8+ comma-separated items = a real full ingredient list
FULL_LIST = re.compile(
    r"(?:aqua|water)(?:\s*\([^)]*\))?(?:\s*,\s*[A-Za-z0-9 \-\(\)/\.%']{2,60}){8,}",
    re.I,
)

raw = extract_all()
for brand, base in SITES.items():
    singles = [p for p in raw if p["brand"] == brand and not SKIP.search(p["handle"])][:4]
    for p in singles:
        r = requests.get(f"{base}/products/{p['handle']}", headers=HEADERS, timeout=15)
        text = re.sub(r"<[^>]+>", " ", r.text)
        text = re.sub(r"\s+", " ", text)
        m = FULL_LIST.search(text)
        print(brand, p["handle"], r.status_code, "FULL LIST FOUND" if m else "no full list")
        if m:
            print("    ", m.group(0)[:300])
        time.sleep(1)