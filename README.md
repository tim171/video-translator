# Video Subtitle Translator

Translate video from any language to English subtitles. Free, local, no API keys.

Uses [OpenAI Whisper](https://github.com/openai/whisper) (open-source) for transcription + translation, and [ffmpeg](https://ffmpeg.org/) for subtitle muxing.

## Quick Start

### 1. Install ffmpeg

**Windows:**
```bash
winget install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt install ffmpeg
```

### 2. Install Python dependencies

**GPU (NVIDIA) — recommended:**
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
```

**CPU only:**
```bash
pip install -r requirements.txt
```

### 3. Run

```bash
python translate_video.py my_video.mp4
```

Output: `my_video_translated.mkv` with a selectable English subtitle track.

## Usage

```
python translate_video.py INPUT [options]

Options:
  -o, --output PATH         Output file path (default: INPUT_translated.mkv)
  -m, --model SIZE          tiny|base|small|medium|large (default: auto)
  --language LANG           Force source language (default: auto-detect)
  --keep-srt                Keep the .srt file after muxing
  --srt-only                Generate .srt only, skip video muxing
  --device DEVICE           cuda|cpu (default: auto-detect)
  --output-format FMT       mkv|mp4 (default: mkv)
```

### Examples

```bash
# Basic usage — auto-detects language, translates to English
python translate_video.py spanish_movie.mp4

# Use the largest model for best accuracy
python translate_video.py lecture.mp4 -m large --keep-srt

# Just generate subtitles, don't modify the video
python translate_video.py clip.mp4 --srt-only

# Output as MP4 instead of MKV
python translate_video.py anime.mkv -o anime_eng.mp4 --output-format mp4

# Force CPU if GPU runs out of memory
python translate_video.py long_video.mp4 --device cpu -m small
```

## Model Guide

| Model  | VRAM  | Speed (1hr video, GPU) | Quality | Best for |
|--------|-------|------------------------|---------|----------|
| tiny   | ~1 GB | ~2 min                 | Rough   | Quick preview, testing |
| base   | ~1 GB | ~4 min                 | Basic   | Short clips |
| small  | ~2 GB | ~10 min                | Good    | CPU users, decent quality |
| medium | ~5 GB | ~20 min                | Great   | **GPU default**, best tradeoff |
| large  | ~10 GB| ~40 min                | Best    | Maximum accuracy |

CPU times are roughly 5-10x slower than GPU times.

The script auto-selects `medium` for GPU and `small` for CPU. Override with `-m`.

## How It Works

1. **Detect** — Whisper auto-detects the source language from the audio
2. **Translate** — Whisper translates speech directly to English text (single-pass, not transcribe-then-translate)
3. **Subtitle** — The script writes timestamped `.srt` subtitle file
4. **Mux** — ffmpeg adds the `.srt` as a selectable subtitle track to the output video (no re-encoding, fast)

The original video is never modified. A new file is created.

## Troubleshooting

### ffmpeg not found
Install ffmpeg as a **system package** (see Quick Start step 1). It is not a pip package.

### CUDA out of memory
Use a smaller model or switch to CPU:
```bash
python translate_video.py video.mp4 -m small
python translate_video.py video.mp4 --device cpu
```

### Subtitles don't appear in the output video
Soft subtitles must be **enabled** in your video player:
- **VLC**: Subtitle menu > Sub Track > Track 1
- **mpv**: Subtitles appear by default
- **Windows Media Player**: May not support soft subs — use VLC instead

### First run is slow / downloading something
Whisper downloads the model on first use (~1.5 GB for `medium`). This only happens once — the model is cached in `~/.cache/whisper/`.

### ModuleNotFoundError: No module named 'whisper'
```bash
pip install openai-whisper
```
Note: the pip package is `openai-whisper`, not `whisper`.

## Python Version

Tested with Python 3.9-3.12. Python 3.13 may work. Python 3.14+ may have compatibility issues with PyTorch/Whisper — if you encounter build errors, install Python 3.12 alongside your current version.

## License

MIT
