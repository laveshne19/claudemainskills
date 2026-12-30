"""Find freely licensed photos on Wikimedia Commons: python3 commons.py "search words" [n]
Prints JSON lines: title, a 1600 px image url, licence, author, page. Only licences that allow reuse with credit are kept
(CC BY, CC BY-SA, CC0, public domain). Always print the author and licence on the card."""
import sys, json, re, html, urllib.request, urllib.parse
q = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
api = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": n * 2, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1600})
import time, urllib.error
for attempt in range(3):                                  # Commons limits busy cloud addresses: wait as told, then try again
    try: d = json.load(urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": "NewsCardTool/1.0 (image search for news cards; python-urllib)"}), timeout=40)); break
    except urllib.error.HTTPError as e:
        if e.code != 429 or attempt == 2: raise SystemExit(f"Commons refused the search: HTTP {e.code}")
        time.sleep(min(int(e.headers.get("Retry-After", "30")) + 3, 70))
out = []
for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
    ii = p["imageinfo"][0]; m = ii.get("extmetadata", {}); lic = m.get("LicenseShortName", {}).get("value", "")
    if not re.match(r"(CC BY(-SA)?( \d\.\d)?|CC0|Public domain)", lic, re.I) or ii.get("width", 0) < 1000: continue
    art = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")))).strip()[:60]
    out.append({"title": p["title"], "url": ii.get("thumburl") or ii["url"], "w": ii["width"], "h": ii["height"], "licence": lic, "author": art, "date": m.get("DateTimeOriginal", {}).get("value", "")[:10], "page": ii.get("descriptionurl")})
for o in out[:n]: print(json.dumps(o, ensure_ascii=False))
