#!/usr/bin/env python3
"""Free image search (no API key). Scrapes Bing Images result pages.
Usage: find_images.py "query" [count] [--site brand.com] [--min 800]
Prints JSON lines: {url, w?, title, page, host}. Prefer the brand's own site with --site."""
import sys, re, json, html, urllib.parse, urllib.request

def search(q, count=30, site=None, minw=0):
    if site: q = f"{q} site:{site}"
    out, seen, first = [], set(), 1
    while len(out) < count and first < 200:
        url = "https://www.bing.com/images/search?" + urllib.parse.urlencode(
            {"q": q, "first": first, "count": 35, "form": "HDRSC2", "adlt": "strict", "cc": "IN", "setlang": "en"})
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/126 Safari/537.36"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
        items = re.findall(r'\sm="(\{[^"]+\})"', page)
        if not items: break
        for m in items:
            try: d = json.loads(html.unescape(m))
            except Exception: continue
            u = d.get("murl")
            if not u or u in seen: continue
            seen.add(u)
            out.append({"url": u, "title": d.get("t", ""), "page": d.get("purl", ""),
                        "host": urllib.parse.urlparse(u).netloc})
        first += 35
    return out[:count]

def shopify(site, q, count=10):
    """Official photos straight from a brand's own Shopify store (boat-lifestyle.com, wiwu.com, gonoise.com ...)."""
    url = f"https://{site}/search/suggest.json?" + urllib.parse.urlencode(
        {"q": q, "resources[type]": "product", "resources[limit]": 5})
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    prods = json.loads(urllib.request.urlopen(req, timeout=30).read())["resources"]["results"]["products"]
    out = []
    for p in prods:
        try:
            r = urllib.request.Request(f"https://{site}/products/{p['handle']}.js", headers={"User-Agent": "Mozilla/5.0"})
            d = json.loads(urllib.request.urlopen(r, timeout=30).read())
        except Exception: continue
        for im in d.get("images", [])[:count]:
            im = ("https:" + im) if im.startswith("//") else im
            if "cdn.shopify.com" in im:   # serve it from the brand's own domain instead
                im = f"https://{site}/cdn/shop/" + ("files/" if "/files/" in im else "products/") + im.split("/")[-1]
            out.append({"url": im, "title": d["title"],
                        "page": f"https://{site}/products/{p['handle']}", "host": site})
    return out

if __name__ == "__main__":
    a = sys.argv[1:]
    site = a[a.index("--site") + 1] if "--site" in a else None
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i-1] not in ("--site", "--min"))]
    n = int(pos[1]) if len(pos) > 1 else 30
    res = []
    if "--shopify" in a:
        try: res = shopify(site, pos[0], n)
        except Exception as e: print("shopify lookup failed:", e, file=sys.stderr)
    for r in res or search(pos[0], n, site):
        print(json.dumps(r, ensure_ascii=False))
