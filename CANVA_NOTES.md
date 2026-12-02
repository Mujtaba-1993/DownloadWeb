# Canva-style features: free open-source plan

## How Canva's editor works
- A design is a JSON document. Each page holds a list of elements (text, image, shape, group, video).
- Each element has a position, size, rotation, opacity, filters and a z-order.
- The client draws the elements and only redraws what changed. Undo/redo is a list of changes.
- Edits sync to a server for multi-user editing. Export redraws the same JSON on a server.

## Free tools for images and designs
- Fabric.js (MIT): canvas objects with select/move/resize/rotate controls and JSON save/load.
- Konva + react-konva (MIT): layered canvas with a transform tool.
- react-design-editor (MIT): open-source editor built on Fabric.js.
- Penpot (MPL): full open-source design tool, a reference for pages, components and team editing.
- Yjs (MIT): multi-user editing.
- rembg (MIT): background removal on your own server.
- Unsplash / Pexels APIs: free stock photos, under their terms.
- Polotno: Canva-like editor on Konva. Commercial use needs a paid licence.

## Free tools for video
- FFmpeg (LGPL/GPL): trim, cut, merge, overlays, text, music, transitions, export.
- Android Media3 Transformer (Apache 2.0): native trim, merge, effects and export on the phone.
- Motion Canvas, Revideo (MIT): animated videos from code.
- Remotion: React video templates. Free only for individuals and very small companies.
- ffmpeg.wasm (MIT): FFmpeg in the browser, slow on long videos.
- Whisper / faster-whisper (MIT): automatic captions.
- Avoid FFmpegKit: retired in early 2025.

## Not free
- Canva's own templates, Pro stock, fonts, music and brand kits (licensed; copying breaks Canva's terms).
- Hosting, storage, AI image/video generation, server rendering at scale.
- Canva's private APIs. Use the official Canva Connect API / Apps SDK instead.
