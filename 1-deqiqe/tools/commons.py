"""Wikimedia Commons-dan pulsuz lisenziyalı video/şəkil namizədləri tapır və yükləyir."""
import json, sys, time, urllib.parse, urllib.request
UA = "OneMinuteVideoBot/1.0 (educational short videos)"
API = "https://commons.wikimedia.org/w/api.php"

def get(params, tries=5):
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "maxlag": 5})
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            time.sleep(5 * (i + 1))
    raise RuntimeError("Commons API failed: " + url)

def search(query, kind="video", limit=8):
    q = query + (" filetype:video" if kind == "video" else " filetype:bitmap")
    d = get({"action": "query", "generator": "search", "gsrnamespace": 6, "gsrsearch": q,
             "gsrlimit": limit, "prop": "imageinfo|videoinfo",
             "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 640,
             "viprop": "url|size|mime|derivatives|extmetadata"})
    out = []
    for p in (d.get("query", {}).get("pages", {}) or {}).values():
        info = (p.get("videoinfo") or p.get("imageinfo") or [{}])[0]
        md = info.get("extmetadata", {})
        out.append({
            "title": p["title"], "w": info.get("width"), "h": info.get("height"),
            "dur": info.get("duration"), "url": info.get("url"), "thumb": info.get("thumburl"),
            "derivs": [x["src"] for x in info.get("derivatives", []) if x.get("transcodekey","").startswith(("1080p","720p"))],
            "license": md.get("LicenseShortName", {}).get("value"),
            "artist": md.get("Artist", {}).get("value", "")[:200],
        })
    return out

if __name__ == "__main__":
    print(json.dumps(search(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "video"), indent=1, ensure_ascii=False))
