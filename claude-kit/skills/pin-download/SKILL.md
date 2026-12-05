---
name: pin-download
description: Search Pinterest and download pin videos/images for free (no login, no paid API) - design ideas and B-roll for aluminium windows/doors reels. Use when the user wants Pinterest ideas, inspiration, references, or sends a pinterest.com/pin link.
---

# Pinterest search + download (free)

Tool: `python3 ~/tools/pindl.py` (public Pinterest web endpoints, no account).

- Search: `pindl.py search "aluminum windows" [--videos] [-n 20]` prints type, title, media URL.
- Grab top results: `pindl.py grab "modern aluminum door design" [--videos] [-n 10] out_dir`
- One pin: `pindl.py get https://www.pinterest.com/pin/<id>/ out_dir`

Notes:
- Videos come as HLS (.m3u8); the tool remuxes them to mp4 with ffmpeg.
- Search in English for more results ("aluminum sliding window", "thermal break door", "glass partition").
- Logged-out ids look like `e1_...`; files are named from the id tail.
- Use downloads for reference and ideas. Do not repost other people's pins as Al Nibras content.
