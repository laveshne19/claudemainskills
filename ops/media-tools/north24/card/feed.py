"""List North 24's latest English articles from its public feed.
python3 feed.py [n]  -> JSON list of {title, link, slug, description, published}"""
import re, html, json, subprocess, sys
n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
s = subprocess.run(["curl", "-sS", "-L", "-m", "40", "https://north24.in/en/rss.xml"], capture_output=True, text=True).stdout
def g(x, t):
    m = re.search(rf"<{t}[^>]*>(.*?)</{t}>", x, re.S)
    return html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1))).strip() if m else ""
out = []
for it in re.findall(r"<item>(.*?)</item>", s, re.S)[:n]:
    link = g(it, "link")
    out.append({"title": g(it, "title"), "link": link, "slug": link.rstrip("/").split("/")[-1], "description": g(it, "description"), "published": g(it, "pubDate")})
print(json.dumps(out, ensure_ascii=False, indent=1))
