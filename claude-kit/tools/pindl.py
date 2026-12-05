#!/usr/bin/env python3
"""Free Pinterest search + downloader (no login, no paid API).

Uses Pinterest's public web resource endpoints (the same ones the site calls).

  python3 ~/tools/pindl.py search "aluminum windows" [--videos] [-n 20]
      List pins: id, type, title, link. Ads are skipped.
  python3 ~/tools/pindl.py get <pin url or id> [out_dir]
      Download the pin's video (mp4 via ffmpeg) or full-size image.
  python3 ~/tools/pindl.py grab "aluminum windows" [--videos] [-n 10] [out_dir]
      Search and download the top results in one go.
"""
import json, os, re, subprocess, sys, urllib.parse, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"


def resource(name, options, source_url):
    q = urllib.parse.urlencode({
        "source_url": source_url,
        "data": json.dumps({"options": options, "context": {}}),
    })
    req = urllib.request.Request(
        f"https://www.pinterest.com/resource/{name}/get/?{q}",
        headers={"User-Agent": UA, "X-Requested-With": "XMLHttpRequest",
                 "X-Pinterest-PWS-Handler": "www/search/[scope].js"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["resource_response"]["data"]


def media(p):
    """Return ('video', url) or ('image', url) for a pin dict."""
    vids = (p.get("videos") or {}).get("video_list") or {}
    sp = p.get("story_pin_data") or {}
    if not vids and sp:  # idea pins keep video in a page block
        for page in sp.get("pages") or []:
            for b in page.get("blocks") or []:
                vids = (b.get("video") or {}).get("video_list") or {}
                if vids:
                    break
            if vids:
                break
    if vids:
        for k in ("V_720P", "V_EXP7", "V_HLSV4", "V_HLSV3_WEB", "V_HLSV3_MOBILE"):
            if k in vids:
                return "video", vids[k]["url"]
        return "video", next(iter(vids.values()))["url"]
    imgs = p.get("images") or {}
    for k in ("orig", "736x", "474x"):
        if k in imgs:
            return "image", imgs[k]["url"]
    return None, None


def search(query, videos=False, n=20):
    scope = "videos" if videos else "pins"
    out, bookmark = [], None
    while len(out) < n:
        opts = {"query": query, "scope": scope, "page_size": 25}
        if bookmark:
            opts["bookmarks"] = [bookmark]
        data = resource("BaseSearchResource", opts,
                        f"/search/{scope}/?q={urllib.parse.quote(query)}")
        res = data.get("results", []) if isinstance(data, dict) else data
        for p in res:
            # logged-out results use encrypted ids ("e1_..."), so filter ads by flag only
            if not isinstance(p, dict) or p.get("is_promoted"):
                continue
            kind, url = media(p)
            if not url or (videos and kind != "video"):
                continue
            out.append({"id": p["id"], "type": kind, "url": url,
                        "title": (p.get("title") or p.get("grid_title") or p.get("description") or "").strip()[:90]})
        bookmark = data.get("bookmark") if isinstance(data, dict) else None
        if not res or not bookmark or bookmark == "-end-":
            break
    return out[:n]


def pin_id(s):
    m = re.search(r"/pin/(\d+)", s)
    return m.group(1) if m else s.strip("/")


def get_pin(pid):
    p = resource("PinResource", {"id": pid, "field_set_key": "detailed"}, f"/pin/{pid}/")
    kind, url = media(p)
    return {"id": pid, "type": kind, "url": url, "title": (p.get("title") or "").strip()[:90]}


def download(item, out_dir="."):
    os.makedirs(out_dir, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9]", "", str(item["id"]))[-16:]
    if item["type"] == "video":
        path = os.path.join(out_dir, f"{name}.mp4")
        if item["url"].endswith(".m3u8"):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", item["url"], "-c", "copy", path], check=True)
        else:
            urllib.request.urlretrieve(item["url"], path)
    else:
        ext = os.path.splitext(urllib.parse.urlparse(item["url"]).path)[1] or ".jpg"
        path = os.path.join(out_dir, f"{name}{ext}")
        req = urllib.request.Request(item["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
            f.write(r.read())
    return path


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    videos = "--videos" in a
    n = int(a[a.index("-n") + 1]) if "-n" in a else (20 if a[0] == "search" else 10)
    rest = [x for i, x in enumerate(a[1:], 1) if x not in ("--videos", "-n") and a[i - 1] != "-n"]
    if a[0] == "search":
        for it in search(rest[0], videos, n):
            print(f"{it['type']}\t{it['title']}\t{it['url']}")
    elif a[0] == "get":
        it = get_pin(pin_id(rest[0]))
        if not it["url"]:
            sys.exit("No media on this pin.")
        print(download(it, rest[1] if len(rest) > 1 else "."))
    elif a[0] == "grab":
        out_dir = rest[1] if len(rest) > 1 else "pins"
        for it in search(rest[0], videos, n):
            try:
                print(download(it, out_dir), "|", it["title"])
            except Exception as e:
                print("skip", it["id"], e)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
