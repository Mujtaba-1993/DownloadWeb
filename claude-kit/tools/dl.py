#!/usr/bin/env python3
"""Universal free video downloader: one command for any social link.

  python3 ~/tools/dl.py <url> [out_dir]

Routes by site (no login, no paid API):
  instagram.com  -> igdl.py (public embed page)
  pinterest.*    -> pindl.py (public resource API)
  snapchat.com   -> Spotlight page ld+json contentUrl
  x.com/twitter  -> cdn.syndication.twimg.com (tweet embed data), best mp4
  anything else  -> yt-dlp (YouTube, TikTok, Facebook, Vimeo, ...)
Prints the saved file path(s).
"""
import json, os, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def save(url, path):
    with open(path, "wb") as f:
        f.write(fetch(url))
    return path


def snapchat(url, out):
    html = fetch(url).decode("utf-8", "ignore")
    m = re.search(r'"contentUrl":"([^"]+)"', html)
    if not m:
        sys.exit("No video on this Snapchat page.")
    sid = re.sub(r"[^A-Za-z0-9]", "", url.rstrip("/").split("/")[-1].split("?")[0])[-16:]
    return [save(json.loads('"' + m.group(1) + '"'), os.path.join(out, f"snap_{sid}.mp4"))]


def twitter(url, out):
    tid = re.search(r"/status(?:es)?/(\d+)", url).group(1)
    d = json.loads(fetch(f"https://cdn.syndication.twimg.com/tweet-result?id={tid}&token=a"))
    paths = []
    for i, m in enumerate(d.get("mediaDetails", [])):
        mp4 = [v for v in m.get("video_info", {}).get("variants", []) if v.get("content_type") == "video/mp4"]
        if mp4:
            best = max(mp4, key=lambda v: v.get("bitrate", 0))
            paths.append(save(best["url"], os.path.join(out, f"x_{tid}_{i}.mp4")))
        elif m.get("type") == "photo":
            paths.append(save(m["media_url_https"] + "?name=orig", os.path.join(out, f"x_{tid}_{i}.jpg")))
    if not paths:
        sys.exit("No media in this post.")
    return paths


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    url = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "."
    os.makedirs(out, exist_ok=True)
    host = re.sub(r"^https?://(www\.|m\.)?", "", url).split("/")[0].lower()
    if "instagram.com" in host:
        code = re.search(r"/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", url)
        name = f"ig_{code.group(1) if code else 'video'}.mp4"
        r = subprocess.run([sys.executable, os.path.join(HERE, "igdl.py"), url, os.path.join(out, name)],
                           capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
        sys.exit(r.returncode)
    if "pinterest." in host or host == "pin.it":
        import pindl
        it = pindl.get_pin(pindl.pin_id(url))
        print(pindl.download(it, out))
        return
    if "snapchat.com" in host:
        print("\n".join(snapchat(url, out)))
        return
    if host in ("x.com", "twitter.com", "mobile.twitter.com"):
        print("\n".join(twitter(url, out)))
        return
    subprocess.run(["yt-dlp", "-q", "--no-warnings", "--js-runtimes", "node", "-o", os.path.join(out, "%(extractor)s_%(id)s.%(ext)s"),
                    "--print", "after_move:filepath", url], check=True)


if __name__ == "__main__":
    main()
