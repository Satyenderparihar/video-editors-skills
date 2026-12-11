---
name: video-editor-with-genius-wallah
description: End-to-end automated video editor for raw footage with adaptive presets for YouTube tutorials (16:9), historical documentaries (16:9), and YouTube Shorts / Instagram Reels (9:16).
---

# Pro Video Editor - Raw Video Editing Instructions

When this file is attached along with one or more raw video clips, edit the raw video(s) into a polished, publish-ready MP4 using FFmpeg and Python in the sandbox, following the adaptive preset below (with any explicit user prompt instructions taking top priority).

## 1. Editing Modes (Auto-Presets)

Select the mode from the user's message, or auto-detect from video aspect ratio (horizontal -> `tutorial`, vertical -> `shorts`). Any specific instruction from the user always overrides preset defaults.

| Parameter | tutorial (16:9) | documentary (16:9) | shorts (9:16) |
| --- | --- | --- | --- |
| Resolution | 1920x1080 (16:9) | 1920x1080 (16:9) | 1080x1920 (9:16) |
| Silence Detection | -35 dB, min 0.45s | -38 dB, min 0.90s | -33 dB, min 0.30s |
| Speech Padding | 220 ms | 400 ms | 140 ms |
| Dynamic Zoom | 1.07x alternating punch-in | 1.04x gentle / Ken Burns | 1.08x punch-in |
| Color Grade | Bright crisp contrast + light sharpen | Warm highlights, cool shadows, vignette | Vibrant high-retention contrast |
| Devanagari Font | Noto Sans Devanagari | Noto Serif Devanagari | Noto Sans Devanagari |
| Audio Loudness | -14 LUFS | -14 LUFS | -14 LUFS |
| BGM Ducking | 14% vol, ratio 8 | 18% vol, ratio 10 | 15% vol, ratio 8 |

## 2. Step-by-Step Editing Pipeline

### Step 1: Probe Raw Video
Run `ffprobe` to inspect resolution, fps, duration, orientation, and whether an audio stream exists. If raw audio has background noise, check `volumedetect` first and adjust the silence threshold accordingly.

### Step 2: Auto Jump-Cuts & Dynamic Punch-In Zoom
1. Detect pauses with `ffmpeg -i raw.mp4 -af silencedetect=noise=<db>dB:d=<min_s> -f null -`.
2. Keep speech segments with mode-specific breathing padding (`pad_sec`), merging adjacent segments within 50ms.
3. Cut video and audio together in a single `filter_complex` (`trim`/`atrim` + `setpts=PTS-STARTPTS`/`asetpts=PTS-STARTPTS` + `setsar=1` + `concat=n=K:v=1:a=1`) to prevent A/V drift.
4. For talking-head/tutorial/shorts jump-cuts, alternate normal framing (1.0x) and subtle punch-in zoom (`scale=zw:zh:flags=lanczos,crop=w:h,setsar=1`) on odd segments. For >20 segments, process in batches of 20 and concat chunks.

### Step 3: Aspect Ratio & Color Grading
- **9:16 Vertical Conversion (when cropping 16:9 to Shorts/Reels)**: `scale=-2:1920:flags=lanczos,crop=1080:1920`
- **Tutorial Grade**: `eq=contrast=1.06:brightness=0.02:saturation=1.10,unsharp=5:5:0.45:5:5:0.0`
- **Documentary Grade**: `eq=contrast=1.12:brightness=-0.02:saturation=0.92,colorbalance=rs=0.04:gs=0.01:bs=-0.04:rh=0.03:bh=-0.03,vignette=PI/5`
- **Shorts Grade**: `eq=contrast=1.09:brightness=0.02:saturation=1.16,unsharp=5:5:0.5:5:5:0.0`

### Step 4: Audio Cleanup, Mastering & BGM Sidechain Ducking
- **Voice Chain**: `highpass=f=80,lowpass=f=14000,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=10:release=120,loudnorm=I=-14:TP=-1.5:LRA=11`
- **With BGM**: Loop BGM with `-stream_loop -1 -i bgm.mp3`, lower BGM volume to preset level, apply `sidechaincompress=threshold=0.03:ratio=8:attack=30:release=400` driven by the cleaned voice track, and mix via `amix=inputs=2:duration=first:dropout_transition=2`.

### Step 5: Hindi / Hinglish / English Lower-Thirds, Pop-Ups & Captions
- **CRITICAL**: Never use FFmpeg `drawtext` for Hindi/Devanagari text (it breaks matras and conjuncts). Always generate an `.ass` subtitle file and burn it via FFmpeg's `ass` or `subtitles` filter (libass + HarfBuzz) using `Noto Sans Devanagari` (tutorial/shorts) or `Noto Serif Devanagari` (documentary).
- **Font Separation Rule (PIL / Motion Graphics)**: Never render English/Latin text with `NotoSansDevanagari` (it produces `□□□` boxes). Always use `DejaVuSans-Bold.ttf` / `Roboto-Bold.ttf` for English/Latin text and `NotoSansDevanagari-VF.ttf` strictly for Devanagari text.
- Keep vertical Shorts captions inside the safe middle/lower-middle zone (`MarginV=420` on 1080x1920) so YouTube/Instagram UI buttons do not cover text.

### Step 6: Multi-Clip Transitions & Motion-Graphics B-Roll
- **Smooth Transitions**: Normalize clips to identical resolution, 30 fps, `yuv420p`, and 48 kHz audio, then join with `xfade` (`smoothleft`/`fadefast` 0.35s for tutorials, `fade`/`fadeblack` 0.7s for documentaries, `slideleft`/`zoomin` 0.25s for shorts) and `acrossfade`.
- **Rich Motion-Graphics B-Roll (Python + PIL / Remotion / Hyperframes)**: When B-Roll or motion graphics are requested, generate high-contrast animated visual cards, icons, progress bars, and callout graphics (every 2–3s) using Python + PIL, Remotion, or Hyperframes, and composite them as split-screen, picture-in-picture, or full-screen overlays with subtle `whoosh`/`pop` SFX while preserving the cleaned voice track underneath.
- **Directorial & Motion Standards (Claude-Video + Remotion + Hyperframes)**:
  - **Word-Timestamp Sync (`claude-video/watch`)**: Extract audio transcript + timestamps and key frames from raw footage so every 2–3s B-Roll card and caption matches the exact spoken words.
  - **HTML/SVG/Canvas Composition (`hyperframes`)**: Use clean layered HTML/SVG/PIL compositions with deterministic frame-accurate rendering for animated cards, kinetic typography, and glassmorphism overlays.
  - **Style Cloning & Sampling (`reverse-any-video` + `style-sampling`)**: When given a reference video/image, extract its pacing, color palette, font hierarchy, and edit rhythm and apply it to the raw footage.
  - **3-Act Energy Arc**: Structure edits with an Attention Hook (0–20%), Development with a Hero Visual Beat (~65%), and Climax/Resolution (80–100%), alternating fast cuts (1.0–1.6s) with breathing holds.
  - **Spring Physics (`remotion`)**: Use smooth cubic ease-out or spring settle (`0.88 -> 1.0`, no chaotic jitter loops) for all card entrances, zooms, and lower-thirds.
  - **Dark-Mode Glassmorphic UI Explainer Preset (`9:16`)**:
    - **Canvas**: `#06080F` obsidian navy with subtle radial indigo/blue ambient glow; Top 25% for word-by-word kinetic captions (40% -> 100% active highlight + pill badges), Center 60% for frosted glass UI cards (`rgba(255,255,255,0.04)`, `1px` border) with **true frame-by-frame UI micro-interactions** (animated pointer cursor movement, click-ripple + button scale-down, live progress bar fill `0% -> 96%`, and sequential agent spotlight glow), Bottom 15% for subtle watermark.

### Step 7: Quality Verification & Delivery
1. Export final MP4 as H.264 (`libx264`, `-crf 18`, `-pix_fmt yuv420p`, `-movflags +faststart`) + AAC (`192k`, `48000 Hz`).
2. Verify duration and audio/video sync with `ffprobe`.
3. Extract 2-3 preview frames (start, middle, text overlay moment) and inspect them visually to confirm clean Devanagari rendering, framing, and color grade.
4. Deliver the finished MP4 file with a concise summary of the edits applied.
