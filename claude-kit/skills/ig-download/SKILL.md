---
name: ig-download
description: Download an Instagram reel/post video for free (no login, no paid API) and break it down for montage - frames grid + word-timed transcript. Use when the user sends an instagram.com/reel or /p/ link, or asks to download / analyse / reuse an Instagram video.
---

# Instagram download (free)

1. Download (public embed page, no account):
   `python3 ~/tools/igdl.py "<url>" /tmp/ig/v.mp4`
   Prints the file path and the caption. Do not use the user's Instagram account or cookies.
   If it fails (private post, embed disabled), ask the user to upload the file.
2. Frames overview: `ffmpeg -i v.mp4 -vf "fps=1/3,scale=240:-1,tile=5x4" -frames:v 1 grid.jpg`, then view grid.jpg.
3. Transcript: `ffmpeg -i v.mp4 -ac 1 -ar 16000 a.wav`, then
   `WhisperModel('base.en', compute_type='int8').transcribe('a.wav', word_timestamps=True)` (faster-whisper; needs `av>=14,<16`).

## Montage toolset (5 tools)
- FFmpeg: cut clips, remove pauses, convert.
- HyperFrames (`hyperframes` CLI): code to motion: titles, captions, animated charts.
- Whisper (faster-whisper): transcript with every word timed.
- yt-dlp: download from YouTube and other sites.
- Playwright: browser automation and screen recording.
