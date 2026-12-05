#!/usr/bin/env python3
"""Free Instagram reel/post video downloader (no login, no paid API).

Reads Instagram's public embed page and pulls the mp4 link from it.
Usage: python3 ~/tools/igdl.py <instagram url or shortcode> [out.mp4]
Prints the saved path and the caption (if found).
"""
import json, re, sys, urllib.request

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 Mobile/15E148")


def shortcode(s):
    m = re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", s)
    return m.group(1) if m else s.strip("/")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def unescape(s):
    # value sits inside a JSON string that is itself inside a JS string
    for _ in range(3):
        try:
            s = json.loads('"' + s + '"')
        except Exception:
            break
    return s.replace("\\/", "/")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    code = shortcode(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else f"{code}.mp4"
    html = get(f"https://www.instagram.com/p/{code}/embed/captioned/").decode("utf-8", "ignore")
    m = re.search(r'video_url\\*"\s*:\s*\\*"(.*?)\\*"', html)
    if not m:
        sys.exit("No video found (photo post, private, or embed disabled).")
    url = unescape(m.group(1))
    with open(out, "wb") as f:
        f.write(get(url))
    print(out)
    c = re.search(r'class="Caption".*?</a>(.*?)<div class="CaptionComments', html, re.S)
    if c:
        txt = re.sub(r"<br\s*/?>", "\n", c.group(1))
        print("CAPTION:", re.sub(r"<[^>]+>", "", txt).strip())


if __name__ == "__main__":
    main()
