import html, json, os, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

LOCAL = "TN"
WORLD = ["US", "IN", "BR", "GB", "FR", "DE", "ID", "JP", "EG", "SA"]
WEEK = 7 * 86400

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read(600000)

def tag(e):
    return e.tag.split("}")[-1]

def child(node, name):
    for e in node:
        if tag(e) == name and e.text:
            return e.text.strip()
    return ""

def trends(geo):
    try:
        root = ET.fromstring(get("https://trends.google.com/trending/rss?geo=" + geo))
    except Exception as err:
        print(geo, err)
        return []
    out = []
    for item in root.iter("item"):
        title = child(item, "title")
        news = [e for e in item if tag(e) == "news_item"]
        heads = [{"t": child(n, "news_item_title"), "u": child(n, "news_item_url")} for n in news]
        traffic = child(item, "approx_traffic")
        out.append({
            "title": title,
            "url": heads[0]["u"] if heads else "https://www.google.com/search?q=" + urllib.parse.quote(title),
            "img": child(item, "picture") or (child(news[0], "news_item_picture") if news else ""),
            "heads": heads[:3],
            "info": (child(news[0], "news_item_source") + " · " if news else "") + traffic,
            "n": int(re.sub(r"\D", "", traffic) or 0),
        })
    return out

def describe(a):
    try:
        page = get(a["url"]).decode("utf-8", "ignore")
    except Exception:
        return
    meta = {}
    for m in re.findall(r"<meta\s[^>]*>", page, re.I):
        at = {k.lower(): v for k, _, v in re.findall(r"""([\w:-]+)\s*=\s*(["'])(.*?)\2""", m, re.S)}
        meta[(at.get("property") or at.get("name") or "").lower()] = html.unescape(at.get("content", ""))
    a["desc"] = (meta.get("og:description") or meta.get("description") or "")[:160]
    a["img"] = meta.get("og:image") or a["img"]

def main():
    try:
        old = json.loads(get(os.environ["SITE_URL"].rstrip("/") + "/trends.json?%d" % time.time()))
    except Exception:
        old = []
    now = int(time.time())
    store = {(a["sec"], a["title"].lower()): a for a in old
             if "added" in a and now - a["added"] < WEEK}
    world = {}
    for geo in WORLD:
        for a in trends(geo):
            k = a["title"].lower()
            if k not in world or a["n"] > world[k]["n"]:
                world[k] = a
    top = sorted(world.values(), key=lambda a: -a["n"])[:20]
    for sec, items in (("local", trends(LOCAL)), ("world", top)):
        for a in items:
            k = (sec, a["title"].lower())
            if k not in store:
                describe(a)
                store[k] = dict(a, sec=sec, added=now)
    result = sorted(store.values(), key=lambda a: (-a["added"], -a["n"]))[:300]
    with open("trends.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
    print(len(result), "items")

main()
