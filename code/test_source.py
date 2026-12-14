#imports
import requests

#sites paths and headers
sites = {
    "cecred": "https://cecred.com",
    "design_essentials": "https://designessentials.com",
}

headers = {"User-Agent": "Mozilla/5.0 (compatible; IST356-class-project)"}

paths = ["/robots.txt", "/products.json?limit=5"]

#for loops with try
for name, base_url in sites.items():
    for path in paths:
        full_url = base_url + path
        print(f"Checking {name}: {full_url}")

        try:
            response = requests.get(full_url, headers=headers, timeout=10)
            print(response.status_code)
            print(response.headers.get("content-type"))
        except requests.RequestException as e:
            print(f"Error fetching {full_url}: {e}")