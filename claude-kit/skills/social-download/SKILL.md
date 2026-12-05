---
name: social-download
description: One-command free downloader for any social video link - Instagram, Pinterest, Snapchat Spotlight, X/Twitter, TikTok, YouTube, Facebook. No login, no paid API. Use whenever the user sends a social media link, or wants a competitor's video for analysis, reference, or B-roll.
---

# Universal social download (free)

`python3 ~/tools/dl.py "<url>" out_dir` prints the saved path(s).

| Site | Method |
|---|---|
| Instagram | public embed page (`igdl.py`), also prints caption |
| Pinterest pin | public resource API (`pindl.py`); search with `pindl.py search` |
| Snapchat Spotlight | page `ld+json` `contentUrl` |
| X / Twitter | `cdn.syndication.twimg.com/tweet-result`, best-bitrate mp4, photos too |
| Others | `yt-dlp` (TikTok, YouTube, Facebook, Vimeo, ...) |

Known limits:
- YouTube may answer 429 from cloud servers: ask the user to upload the file.
- Private posts and disabled embeds fail: ask the user to upload.
- Never use the user's own account cookies.

After download, break it down for montage: frames grid with ffmpeg, transcript with faster-whisper (see `ig-download`).
Use competitor videos for analysis and reference only; do not repost them.
