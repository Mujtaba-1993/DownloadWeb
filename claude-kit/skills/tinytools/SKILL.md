---
name: tinytools
description: Local TinyWow-style toolbox - remove image background, compress/resize/convert images (HEIC too), compress/trim/gif/mute/9:16 video, extract audio, merge/split PDF, PDF to images, Word/Excel to PDF, CSV/JSON/XLSX conversion. Free, no site, no captcha, no limits. Use for any small file chore the user would otherwise do on tinywow.com or similar online tool sites.
---

# tinytools (local, free)

`python3 ~/tools/tinytools.py <command> <input> [output] [options]`; run it with no arguments for the full list.

| Need | Command |
|---|---|
| Remove background | `removebg in.jpg [out.png]` |
| Shrink image / resize / convert / grayscale / mirror / circle | `compress`, `resize -w 1080`, `convert in.heic out.jpg`, `gray`, `flip`, `circle` |
| Images to PDF | `img2pdf a.jpg b.jpg out.pdf` |
| Shrink video | `vcompress in.mp4 [out] [-crf 28]` |
| Cut a clip | `trim in.mp4 out.mp4 -s 5 -t 10` |
| Video to GIF / audio / mute | `gif`, `audio`, `mute` |
| Reel format 9:16 | `vertical in.mp4 [out]` |
| PDF | `pdfmerge`, `pdfsplit`, `pdf2img`, `office2pdf` |
| Data | `csv2json`, `json2csv`, `xlsx2csv` |

Notes:
- tinywow.com itself is protected by Cloudflare Turnstile (a captcha). Do not try to get around it; this toolbox does the same jobs locally instead.
- `removebg` downloads a small model on first use (needs internet once).
- Tools TinyWow lists that are NOT covered here (AI image generation, watermark/object removal, colorize) need an AI model: use the Higgsfield, Canva or Gemini connectors when the user asks.
