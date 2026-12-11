---
name: voiceover-master
description: Generate high-retention, viral Reels-style Hindi/Hinglish voiceovers using Satyanarayan Verma's Cartesia sonic-3 cloned voice (Studio Punchy & Crazy Viral presets) or free unlimited edge-tts neural fallback.
---

# Viral Voiceover Master Skill

Use this skill whenever generating Hindi/Hinglish voiceovers for Reels, Shorts, or Documentaries.

## 1. Primary: Cartesia `sonic-3` (Original Human Cloned Voice)
- **Voice ID**: `d76254b8-178a-4a36-8ce1-3f932acbefb5`
- **API Key**: Auto-lookup `CARTESIA_API_KEY` from environment or `~/.antigem/memory/` (never hardcode or print).
- **Generation Config**: `{"speed": 1.0, "volume": 1.0, "emotion": "excited"}`, `language: "hi"`.

### Preset A: Crazy Viral Reel Edition (Maximum Retention)
Best for fast-paced, high-energy Reels so viewers never skip:
```bash
ffmpeg -y -i voiceover_raw.wav \
  -af "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB:stop_periods=-1:stop_duration=0.10:stop_threshold=-42dB,atempo=1.06,acompressor=threshold=-18dB:ratio=3:attack=5:release=50:makeup=2,bass=g=3:f=100,treble=g=3.5:f=5500,loudnorm=I=-13:TP=-1.0:LRA=9" \
  -c:a libmp3lame -b:a 192k voiceover_crazy.mp3
```

### Preset B: Studio Punchy Edition (Natural 1.0x Speed)
Best for clean, natural-speed explainers with tight pauses:
```bash
ffmpeg -y -i voiceover_raw.wav \
  -af "silenceremove=start_periods=1:start_silence=0.06:start_threshold=-45dB:stop_periods=-1:stop_duration=0.18:stop_threshold=-45dB,bass=g=2.5:f=110,treble=g=2.5:f=5000,loudnorm=I=-14:TP=-1.5:LRA=11" \
  -c:a libmp3lame -b:a 192k voiceover_upgraded.mp3
```

## 2. Free Unlimited Fallback: `edge-tts`
```bash
edge-tts --voice hi-IN-MadhurNeural --rate="+10%" --pitch="+4Hz" -f script.txt --write-media voiceover_edge_raw.mp3
ffmpeg -y -i voiceover_edge_raw.mp3 \
  -af "silenceremove=start_periods=1:start_silence=0.08:start_threshold=-50dB,bass=g=2:f=110,treble=g=2:f=5000,loudnorm=I=-14:TP=-1.5:LRA=11" \
  -c:a libmp3lame -b:a 192k voiceover_edge.mp3
```
