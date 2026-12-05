#!/usr/bin/env python3
"""TinyWow-style toolbox that runs locally: no site, no captcha, no limits.

  python3 ~/tools/tinytools.py <command> <input> [output] [options]

IMAGE
  removebg  in.jpg [out.png]            remove background (rembg, first run downloads a model)
  compress  in.jpg [out.jpg] [-q 70]    shrink image size
  resize    in.jpg [out] -w 1080 [-h N] keep aspect when only one side is given
  convert   in.heic out.jpg             any image format <-> any (HEIC supported)
  gray      in.jpg [out]                grayscale
  flip      in.jpg [out] [--v]          mirror horizontally (or vertically with --v)
  circle    in.jpg [out.png]            circular crop
  img2pdf   a.jpg b.jpg ... out.pdf     images into one PDF
VIDEO
  vcompress in.mp4 [out.mp4] [-crf 28]  shrink video
  trim      in.mp4 out.mp4 -s 5 -t 10   start at 5s, keep 10s
  gif       in.mp4 [out.gif] [-w 480]   video to gif
  audio     in.mp4 [out.mp3]            extract audio
  mute      in.mp4 [out.mp4]            remove audio
  vertical  in.mp4 [out.mp4]            crop/scale to 1080x1920 (9:16)
PDF
  pdfmerge  a.pdf b.pdf ... out.pdf
  pdfsplit  in.pdf out_dir              one file per page
  pdf2img   in.pdf out_dir              pages to PNG
  office2pdf in.docx|xlsx|pptx [out_dir]
DATA
  csv2json in.csv [out.json]    json2csv in.json [out.csv]    xlsx2csv in.xlsx [out.csv]
"""
import csv, json, os, subprocess, sys


def opt(a, name, default=None, cast=str):
    if name in a:
        i = a.index(name)
        v = cast(a[i + 1])
        del a[i:i + 2]
        return v
    return default


def flag(a, name):
    if name in a:
        a.remove(name)
        return True
    return False


def out_for(inp, out, suffix, ext=None):
    if out:
        return out
    base, e = os.path.splitext(inp)
    return f"{base}{suffix}{ext or e}"


def ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def main(a):
    if not a or a[0] in ("-h", "--help", "help"):
        sys.exit(__doc__)
    cmd, rest = a[0], a[1:]
    if cmd == "img2pdf":
        import img2pdf
        *imgs, out = rest
        open(out, "wb").write(img2pdf.convert(imgs))
        return print(out)
    if cmd == "pdfmerge":
        from pypdf import PdfWriter
        *pdfs, out = rest
        w = PdfWriter()
        for p in pdfs:
            w.append(p)
        w.write(out)
        return print(out)

    q = opt(rest, "-q", 70, int); w_ = opt(rest, "-w", None, int); h_ = opt(rest, "-h", None, int)
    crf = opt(rest, "-crf", 28, int); ss = opt(rest, "-s", None, float); tt = opt(rest, "-t", None, float)
    vflip = flag(rest, "--v")
    inp = rest[0] if rest else sys.exit(__doc__)
    out = rest[1] if len(rest) > 1 else None

    if cmd in ("removebg", "compress", "resize", "convert", "gray", "flip", "circle"):
        from PIL import Image, ImageOps, ImageDraw
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except Exception:
            pass
        im = Image.open(inp)
        if cmd == "removebg":
            from rembg import remove
            out = out_for(inp, out, "_nobg", ".png")
            remove(im).save(out)
        elif cmd == "compress":
            out = out_for(inp, out, "_small", ".jpg")
            im.convert("RGB").save(out, "JPEG", quality=q, optimize=True)
        elif cmd == "resize":
            out = out_for(inp, out, "_resized")
            W, H = im.size
            nw = w_ or (round(W * h_ / H) if h_ else W)
            nh = h_ or round(H * nw / W)
            im.resize((nw, nh), Image.LANCZOS).save(out)
        elif cmd == "convert":
            out = out or sys.exit("convert needs an output path")
            im.convert("RGB" if out.lower().endswith((".jpg", ".jpeg")) else im.mode).save(out)
        elif cmd == "gray":
            out = out_for(inp, out, "_gray")
            ImageOps.grayscale(im).save(out)
        elif cmd == "flip":
            out = out_for(inp, out, "_flip")
            (ImageOps.flip if vflip else ImageOps.mirror)(im).save(out)
        else:
            out = out_for(inp, out, "_circle", ".png")
            s = min(im.size)
            im = ImageOps.fit(im.convert("RGBA"), (s, s))
            m = Image.new("L", (s, s), 0)
            ImageDraw.Draw(m).ellipse((0, 0, s, s), fill=255)
            im.putalpha(m)
            im.save(out)
        return print(out)

    if cmd == "vcompress":
        out = out_for(inp, out, "_small", ".mp4")
        ff("-i", inp, "-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-c:a", "aac", "-b:a", "128k", out)
    elif cmd == "trim":
        out = out or sys.exit("trim needs an output path")
        args = (["-ss", str(ss)] if ss else []) + ["-i", inp] + (["-t", str(tt)] if tt else [])
        ff(*args, "-c:v", "libx264", "-c:a", "aac", out)
    elif cmd == "gif":
        out = out_for(inp, out, "", ".gif")
        ff("-i", inp, "-vf", f"fps=12,scale={w_ or 480}:-1:flags=lanczos", out)
    elif cmd == "audio":
        out = out_for(inp, out, "", ".mp3")
        ff("-i", inp, "-vn", "-q:a", "2", out)
    elif cmd == "mute":
        out = out_for(inp, out, "_mute")
        ff("-i", inp, "-an", "-c:v", "copy", out)
    elif cmd == "vertical":
        out = out_for(inp, out, "_9x16", ".mp4")
        ff("-i", inp, "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
           "-c:v", "libx264", "-crf", "20", "-c:a", "aac", out)
    elif cmd == "pdfsplit":
        from pypdf import PdfReader, PdfWriter
        out = out or "pages"
        os.makedirs(out, exist_ok=True)
        n = 0
        for n, p in enumerate(PdfReader(inp).pages, 1):
            w = PdfWriter(); w.add_page(p); w.write(os.path.join(out, f"page_{n:03d}.pdf"))
        out = f"{out}/ ({n} pages)"
    elif cmd == "pdf2img":
        out = out or "pages"
        os.makedirs(out, exist_ok=True)
        subprocess.run(["pdftoppm", "-png", "-r", "150", inp, os.path.join(out, "page")], check=True)
    elif cmd == "office2pdf":
        out = out or "."
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", out, inp],
                       check=True, capture_output=True)
        out = os.path.join(out, os.path.splitext(os.path.basename(inp))[0] + ".pdf")
    elif cmd == "csv2json":
        out = out_for(inp, out, "", ".json")
        json.dump(list(csv.DictReader(open(inp, encoding="utf-8-sig"))), open(out, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
    elif cmd == "json2csv":
        out = out_for(inp, out, "", ".csv")
        rows = json.load(open(inp, encoding="utf-8"))
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with open(out, "w", newline="", encoding="utf-8-sig") as f:
            wr = csv.DictWriter(f, keys); wr.writeheader(); wr.writerows(rows)
    elif cmd == "xlsx2csv":
        import openpyxl
        out = out_for(inp, out, "", ".csv")
        ws = openpyxl.load_workbook(inp, data_only=True).active
        with open(out, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(ws.iter_rows(values_only=True))
    else:
        sys.exit(f"unknown command: {cmd}\n{__doc__}")
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
