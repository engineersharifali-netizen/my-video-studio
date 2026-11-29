import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "SharifAutomationVideoAgent/0.3 (educational video production)"
ALLOWED_LICENSE_URLS = (
    "creativecommons.org/publicdomain/zero/",
    "creativecommons.org/licenses/by/",
    "creativecommons.org/licenses/by-sa/",
)

def _request(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as response:
        return response.read()

def _clean_query(topic):
    words = re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", str(topic or ""))
    stop = {"how", "what", "with", "from", "into", "that", "this", "about", "show", "scene", "image", "visual"}
    words = [w for w in words if w.lower() not in stop]
    return " ".join(words[:7]) or "industrial automation"

def _license_allowed(meta):
    short = (meta.get("LicenseShortName") or {}).get("value", "").strip().lower()
    url = (meta.get("LicenseUrl") or {}).get("value", "").strip().lower()
    if "public domain" in short or short in {"cc0", "pd"}:
        return True
    if any(x in short for x in ("nc", "nd", "noncommercial", "no derivatives")):
        return False
    return any(x in url for x in ALLOWED_LICENSE_URLS)

def fetch_commons_images(topic, out_dir, limit=1, fallback_queries=None):
    """Download reusable photographic context; these images are never technical evidence."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    query = _clean_query(topic)
    search_terms = [query]
    for item in fallback_queries or []:
        clean = _clean_query(item)
        if clean and clean not in search_terms:
            search_terms.append(clean)
    results, credits, seen = [], [], set()
    for search_term in search_terms:
        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": search_term, "gsrnamespace": 6,
            "gsrlimit": max(8, limit * 5),
            "prop": "imageinfo", "iiprop": "url|extmetadata|mime",
            "iiurlwidth": 1800
        }
        url = API + "?" + urllib.parse.urlencode(params)
        try:
            data = json.loads(_request(url).decode("utf-8"))
            pages = (data.get("query") or {}).get("pages") or {}
            print("Commons search:", search_term, "returned", len(pages), "candidates")
        except Exception as exc:
            print("Commons search unavailable:", str(exc))
            continue
        for page in sorted(pages.values(), key=lambda p: p.get("index", 9999)):
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            mime = info.get("mime", "")
            title = page.get("title", "")
            if title in seen:
                continue
            if mime and (not mime.startswith("image/") or mime in ("image/svg+xml", "image/gif")):
                continue
            if title.lower().endswith((".svg", ".gif", ".pdf", ".djvu", ".ogg", ".webm")):
                continue
            if not _license_allowed(meta):
                continue
            image_url = info.get("thumburl") or info.get("url")
            if not image_url:
                continue
            try:
                raw = _request(image_url)
                path = out_dir / ("commons_%02d.jpg" % (len(results) + 1))
                path.write_bytes(raw)
                with Image.open(path) as im:
                    im.convert("RGB").save(path, "JPEG", quality=90, optimize=True)
                artist = (meta.get("Artist") or {}).get("value", "Unknown")
                source = (meta.get("ObjectName") or {}).get("value", title)
                attribution = (meta.get("Credit") or {}).get("value", "")
                page_url = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
                results.append(str(path))
                credits.append({
                    "file": path.name, "title": source, "artist_html": artist,
                    "license": (meta.get("LicenseShortName") or {}).get("value", ""),
                    "credit": attribution, "source": page_url
                })
                seen.add(title)
                if len(results) >= limit:
                    break
            except Exception as exc:
                print("Skipping Commons asset:", str(exc))
        if len(results) >= limit:
            break
    (out_dir / "attribution.json").write_text(json.dumps({
        "provider": "Wikimedia Commons", "query": query, "assets": credits
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Reusable photo assets:", len(results), "(license metadata saved in attribution.json)")
    return results
