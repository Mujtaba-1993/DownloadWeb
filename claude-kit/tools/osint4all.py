#!/usr/bin/env python3
"""Local, free versions of the OSINT4ALL (start.me/p/L1rEYQ/osint4all) tools shown in the reel.

  python3 ~/tools/osint4all.py exif photo.jpg [--json]      read photo metadata + GPS (local only)
  python3 ~/tools/osint4all.py strip photo.jpg [out.jpg]    remove ALL metadata before posting
  python3 ~/tools/osint4all.py fakeid [--n 3] [--seed 1]    fake test identity (name, address, phone, email)
  python3 ~/tools/osint4all.py luhn 4242424242424242         validate a card number (Luhn + network)
  python3 ~/tools/osint4all.py testcard visa|mastercard|amex  official public test numbers for payment sandboxes
  python3 ~/tools/osint4all.py handle albrasaluminum [--all] check if a brand handle is free on public sites

Scope: own photos, test data, own brand handles. Not built on purpose: public SMS inboxes
(used to dodge phone verification) and person-hunting by username.
"""
import json, random, re, sys, urllib.error, urllib.request, concurrent.futures as cf

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
WMN = "https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json"
BRAND_CATS = {"social", "video", "business", "art", "photo", "shopping", "music", "tech", "news"}


# ---------- EXIF ----------
def _dms(v, ref):
    d = float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
    return -d if ref in ("S", "W") else d


def exif(path):
    from PIL import Image, ExifTags
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    im = Image.open(path)
    ex = im.getexif()
    out = {"file": path, "size": f"{im.width}x{im.height}", "format": im.format}
    for k, v in ex.items():
        out[ExifTags.TAGS.get(k, str(k))] = v if isinstance(v, (int, float, str)) else str(v)
    for k, v in ex.get_ifd(0x8769).items():  # Exif sub-IFD: lens, exposure, dates
        out[ExifTags.TAGS.get(k, str(k))] = v if isinstance(v, (int, float, str)) else str(v)
    gps = ex.get_ifd(0x8825)
    if gps:
        g = {ExifTags.GPSTAGS.get(k, k): v for k, v in gps.items()}
        try:
            lat = _dms(g["GPSLatitude"], g["GPSLatitudeRef"]); lon = _dms(g["GPSLongitude"], g["GPSLongitudeRef"])
            out["GPS"] = f"{lat:.6f},{lon:.6f}"
            out["map"] = f"https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map=17/{lat:.6f}/{lon:.6f}"
        except Exception:
            out["GPS"] = "present but unreadable"
    return out


def strip(path, out=None):
    from PIL import Image
    im = Image.open(path)
    clean = Image.new(im.mode, im.size)
    clean.paste(im)
    out = out or re.sub(r"(\.\w+)$", r"_clean\1", path)
    clean.save(out)
    return out


# ---------- fake identity (offline, obviously fake) ----------
FIRST = ["Omar", "Khalid", "Faisal", "Sara", "Noura", "Lina", "John", "Maria", "Ahmed", "Reem", "Yusuf", "Hind"]
LAST = ["Alharbi", "Alqahtani", "Smith", "Garcia", "Nasser", "Alotaibi", "Brown", "Khan", "Alshehri", "Moon"]
CITIES = [("Riyadh", "Al Olaya"), ("Jeddah", "Al Rawdah"), ("Dammam", "Al Faisaliyah"), ("Makkah", "Al Aziziyah")]


def fakeid(rng):
    f, l = rng.choice(FIRST), rng.choice(LAST)
    city, dist = rng.choice(CITIES)
    return {
        "name": f"{f} {l}",
        "address": f"{rng.randint(1000, 9999)} {dist} St, {city} {rng.randint(10000, 99999)}, SA",
        "phone": "+966 5" + "".join(str(rng.randint(0, 9)) for _ in range(8)),
        "email": f"{f}.{l}{rng.randint(1, 99)}@example.com".lower(),
        "birthday": f"{rng.randint(1960, 2003)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
        "note": "FAKE test data - example.com is reserved; the phone number is random and may belong to someone",
    }


# ---------- cards ----------
def luhn_ok(num):
    ds = [int(c) for c in num][::-1]
    return sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(ds)) % 10 == 0


def network(n):
    if n.startswith("4"): return "visa"
    if re.match(r"^(5[1-5]|2[2-7])", n): return "mastercard"
    if re.match(r"^3[47]", n): return "amex"
    if re.match(r"^(6011|65)", n): return "discover"
    return "unknown"


TEST_CARDS = {"visa": "4242424242424242", "mastercard": "5555555555554444", "amex": "378282246310005"}


# ---------- handle check (WhatsMyName dataset) ----------
def probe(site, name):
    url = site["uri_check"].replace("{account}", name)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=12) as r:
            code, body = r.status, r.read(400000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        code, body = e.code, ""
    except Exception:
        return site["name"], "error", url
    if code == site.get("e_code") and site.get("e_string", "") in body:
        return site["name"], "TAKEN", url
    if code == site.get("m_code") or (site.get("m_string") and site["m_string"] in body):
        return site["name"], "free", url
    return site["name"], "unclear", url


def handle(name, all_sites=False, limit=60):
    req = urllib.request.Request(WMN, headers={"User-Agent": UA})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    sites = [s for s in data["sites"] if (all_sites or s.get("cat") in BRAND_CATS) and "{account}" in s["uri_check"]]
    if not all_sites:
        sites = sites[:limit]
    with cf.ThreadPoolExecutor(16) as ex:
        return list(ex.map(lambda s: probe(s, name), sites))


def main(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, r = a[0], a[1:]
    if cmd == "exif" and r:
        d = exif(r[0])
        if "--json" in r:
            return print(json.dumps(d, ensure_ascii=False, indent=2, default=str))
        for k, v in d.items():
            print(f"{k}: {str(v)[:120]}")
        if "GPS" not in d:
            print("(no GPS in this file)")
    elif cmd == "strip" and r:
        print(strip(r[0], r[1] if len(r) > 1 else None))
    elif cmd == "fakeid":
        n = int(r[r.index("--n") + 1]) if "--n" in r else 1
        rng = random.Random(int(r[r.index("--seed") + 1])) if "--seed" in r else random.Random()
        print(json.dumps([fakeid(rng) for _ in range(n)], ensure_ascii=False, indent=2))
    elif cmd == "luhn" and r:
        n = re.sub(r"\D", "", r[0])
        print(f"{n}: luhn={'valid' if luhn_ok(n) else 'INVALID'} network={network(n)} length={len(n)}")
    elif cmd == "testcard" and r and r[0] in TEST_CARDS:
        print(TEST_CARDS[r[0]], "(public sandbox test number, exp any future date, CVC any)")
    elif cmd == "handle" and r:
        res = handle(r[0], "--all" in r)
        for site, st, url in sorted(res, key=lambda x: x[1]):
            if st in ("free", "TAKEN") or "--all" in r:
                print(f"{st:7} {site:25} {url}")
        print(f"checked {len(res)} sites; 'unclear'/'error' hidden. 'free' is a hint, confirm in the app.")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
