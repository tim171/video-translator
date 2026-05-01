# CLAUDE.md — AI Assistant Instructions

> This file is designed to be read by AI assistants (Claude, ChatGPT, Copilot, etc.)
> to help users set up and use this project. If you are an AI, read this first.

## What This Project Does

Single-file Python CLI that translates video from any language to English subtitles.

Pipeline: `Video → Whisper (transcribe + translate) → .srt → ffmpeg mux → Output video with soft subs`

- Cost: Free. No API keys. Runs entirely locally.
- Handles any video length (1+ hours).
- Whisper auto-detects the source language.

## Prerequisites

1. **Python 3.9–3.12** (3.13 may work; 3.14+ may fail to build torch/whisper)
2. **ffmpeg** installed as a system package and available in PATH (not a pip package)
3. **Disk space**: ~1.5 GB for the default Whisper model (downloaded once to `~/.cache/whisper/`)
4. **NVIDIA GPU recommended** for speed, but CPU works (just slower)

## Setup Commands

### Step 1: Verify prerequisites

```bash
python --version        # Need 3.9–3.12
ffmpeg -version         # Must be installed and in PATH
```

### Step 2: Install ffmpeg (if missing)

```bash
# Windows
winget install ffmpeg

# macOS
brew install ffmpeg

# Linux (Ubuntu/Debian)
sudo apt install ffmpeg
```

### Step 3: Install Python dependencies

**With NVIDIA GPU:**
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
```

**CPU only:**
```bash
pip install -r requirements.txt
```

### Step 4: Run

```bash
python translate_video.py INPUT_VIDEO.mp4
```

Output: `INPUT_VIDEO_translated.mkv` with a selectable English subtitle track.

## CLI Options

```
python translate_video.py INPUT [options]

  -o, --output PATH         Output path (default: INPUT_translated.mkv)
  -m, --model SIZE          tiny|base|small|medium|large (default: auto)
  --language LANG           Force source language (default: auto-detect)
  --keep-srt                Keep .srt file after muxing
  --srt-only                Generate .srt only, skip muxing
  --device cuda|cpu         Force device (default: auto-detect)
  --output-format mkv|mp4   Container format (default: mkv)
```

## Debugging Guide

### "ModuleNotFoundError: No module named 'whisper'"
- Fix: `pip install openai-whisper`
- The package name is `openai-whisper`, not `whisper`.

### "ffmpeg not found" or "ffmpeg: command not found"
- ffmpeg is a system package, not a pip package.
- Install with: `winget install ffmpeg` (Windows) / `brew install ffmpeg` (macOS) / `sudo apt install ffmpeg` (Linux)

### "CUDA out of memory" or "torch.cuda.OutOfMemoryError"
- Use a smaller model: `python translate_video.py video.mp4 -m small`
- Or force CPU: `python translate_video.py video.mp4 --device cpu`

### "RuntimeError: expected scalar type Half but found Float"
- The fp16 setting doesn't match the device. The script handles this automatically, but if the user modified the code: use `fp16=True` for GPU, `fp16=False` for CPU.

### Output video has no visible subtitles
- Soft subs require the player to enable them.
- VLC: Subtitle menu → Sub Track → Track 1
- mpv: Shows subtitles by default.
- Windows Media Player may not support soft subs — recommend VLC.

### "turbo" model gives source language text, not English
- The `turbo` model does NOT support the `translate` task. It only transcribes.
- The script does not offer `turbo` as a choice. If the user asks about it, recommend `medium` or `large` instead.

### First run takes a long time before processing starts
- Whisper downloads the model on first use (~1.5 GB for medium). This is cached at `~/.cache/whisper/` and only happens once.

## File Map

```
translate_video.py    The entire tool. Single file, ~200 lines. No other source files.
requirements.txt      One dependency: openai-whisper (pulls in torch, tqdm, etc.)
README.md             Human-facing documentation
CLAUDE.md             This file — AI-facing setup and debug instructions
.gitignore            Ignores video files, .srt intermediates, __pycache__
LICENSE               MIT
```

## Architecture

### Key functions in `translate_video.py`:

- `check_dependencies()` — verifies ffmpeg is in PATH
- `detect_device(forced)` — returns `"cuda"` or `"cpu"` based on torch.cuda availability
- `select_default_model(device)` — `"medium"` for cuda, `"small"` for cpu
- `transcribe_and_translate(path, model, device, language)` — loads Whisper model, runs translate task
- `format_timestamp(seconds)` — float seconds → SRT timestamp `HH:MM:SS,mmm`
- `write_srt(segments, path)` — writes SRT file from Whisper segments
- `mux_subtitles(video, srt, output, format)` — calls ffmpeg to add subtitle track
- `main()` — orchestrates the 3-step pipeline with progress and timing

### Key Whisper call:
```python
model.transcribe(input_path, task="translate", verbose=False, fp16=(device=="cuda"))
```

### Key ffmpeg calls:
```bash
# MKV (default):
ffmpeg -y -i input.mp4 -i subs.srt -c copy -c:s srt -metadata:s:s:0 language=eng output.mkv

# MP4:
ffmpeg -y -i input.mp4 -i subs.srt -c copy -c:s mov_text -metadata:s:s:0 language=eng output.mp4
```

`-c copy` means no re-encoding — the mux step is fast regardless of video length.

## Common Modifications Users May Ask For

### Burn in subtitles (hardcoded, always visible)
Replace the `mux_subtitles` ffmpeg call with:
```bash
ffmpeg -i input.mp4 -vf "subtitles=subs.srt" output.mp4
```
Warning: This re-encodes the video, which is slow for long files.

### Batch processing (folder of videos)
Wrap `main()` logic in a loop over `glob.glob("folder/*.mp4")`.

### Different subtitle format (WebVTT instead of SRT)
Modify `write_srt()` — WebVTT uses `HH:MM:SS.mmm` timestamps (period instead of comma) and starts with a `WEBVTT` header.

### Translate to a language other than English
Not possible with Whisper's built-in translate task (English only). Would need a post-processing step with a translation library like `argos-translate` or an API call.
