import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "SharifAutomationVideoAgent/0.2 (educational video production; contact via GitHub repository)"
ALLOWED = ("CC0", "CC BY", "CC BY-SA", "Public domain", "public domain")

def _request(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=18) as response:
        return response.read()

def _clean_query(topic):
    words = re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", topic)
    stop = {"how", "what", "with", "from", "into", "controls", "control", "basics", "industrial", "automation"}
    words = [w for w in words if w.lower() not in stop]
    return " ".join(words[:5]) or "industrial automation factory"

def fetch_commons_images(topic, out_dir, limit=5):
    """Fetch reusable photographic context only; never treat stock photos as technical diagrams."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    query = _clean_query(topic)
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": query + " industrial", "gsrnamespace": 6,
        "gsrlimit": max(8, limit * 3),
        "prop": "imageinfo", "iiprop": "url|extmetadata|mime",
        "iiurlwidth": 1600
    }
    pages = {}
    for search_term in (query + " industrial", "industrial factory machinery", "electric motor industrial plant"):
        params["gsrsearch"] = search_term
        url = API + "?" + urllib.parse.urlencode(params)
        try:
            data = json.loads(_request(url).decode("utf-8"))
            pages = (data.get("query") or {}).get("pages") or {}
            print("Commons search:", search_term, "returned", len(pages), "file candidates")
        except Exception as exc:
            print("Commons search unavailable for", search_term, ":", str(exc))
            continue
        if pages:
            break
    results, credits = [], []
    for page in sorted(pages.values(), key=lambda p: p.get("index", 9999)):
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        mime = info.get("mime", "")
        filename = page.get("title", "").lower()
        license_name = (meta.get("LicenseShortName") or {}).get("value", "")
        if mime and (not mime.startswith("image/") or mime in ("image/svg+xml", "image/gif")):
            continue
        if filename.endswith((".svg", ".gif", ".pdf", ".djvu", ".ogg", ".webm")):
            continue
        if not any(x.lower() in license_name.lower() for x in ALLOWED):
            print("Skipping unverified license:", page.get("title"), repr(license_name))
            continue
        image_url = info.get("thumburl") or info.get("url")
        print("Commons candidate:", page.get("title"), "mime=", mime, "license=", license_name, "url=", bool(image_url))
        if not image_url:
            continue
        try:
            raw = _request(image_url)
            path = out_dir / ("commons_%02d.jpg" % (len(results) + 1))
            path.write_bytes(raw)
            with Image.open(path) as im:
                im.convert("RGB").save(path, "JPEG", quality=88, optimize=True)
            artist = (meta.get("Artist") or {}).get("value", "Unknown")
            source = (meta.get("ObjectName") or {}).get("value", page.get("title", "Wikimedia Commons image"))
            attribution = (meta.get("Credit") or {}).get("value", "")
            page_url = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(page.get("title", "").replace(" ", "_"))
            results.append(str(path))
            credits.append({
                "file": path.name, "title": source, "artist_html": artist,
                "license": license_name, "credit": attribution, "source": page_url
            })
            if len(results) >= limit:
                break
        except Exception as exc:
            print("Skipping Commons asset:", str(exc))
    (out_dir / "attribution.json").write_text(json.dumps({
        "provider": "Wikimedia Commons", "query": query, "assets": credits
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Reusable photo assets:", len(results), "(Wikimedia Commons; see attribution.json)")
    return results
