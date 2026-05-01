#!/usr/bin/env python3
"""Translate video from any language to English subtitles using Whisper + ffmpeg."""

import argparse
import subprocess
import sys
import time
from pathlib import Path


def check_dependencies():
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except FileNotFoundError:
        print("Error: ffmpeg not found in PATH.")
        print()
        print("Install ffmpeg:")
        print("  Windows:  winget install ffmpeg")
        print("  macOS:    brew install ffmpeg")
        print("  Linux:    sudo apt install ffmpeg")
        sys.exit(1)


def detect_device(torch, forced=None):
    if forced:
        if forced == "cuda" and not torch.cuda.is_available():
            print("Warning: CUDA requested but not available. Falling back to CPU.")
            return "cpu"
        return forced
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return device


def select_default_model(device):
    return "medium" if device == "cuda" else "small"


def transcribe_and_translate(whisper, input_path, model_size, device, language=None):
    print(f"Loading Whisper model '{model_size}' on {device}...")
    load_start = time.time()
    model = whisper.load_model(model_size, device=device)
    print(f"Model loaded in {time.time() - load_start:.1f}s")

    print()
    print("Transcribing and translating to English...")
    print("(This may take a while for long videos)")
    print()

    transcribe_opts = {
        "task": "translate",
        "verbose": False,
        "fp16": device == "cuda",
    }
    if language:
        transcribe_opts["language"] = language

    result = model.transcribe(str(input_path), **transcribe_opts)
    return result


def format_timestamp(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments, srt_path):
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            f.write(f"{i}\n")
            f.write(f"{format_timestamp(seg['start'])} --> {format_timestamp(seg['end'])}\n")
            f.write(f"{seg['text'].strip()}\n\n")
    return len(segments)


def mux_subtitles(input_video, srt_path, output_path, output_format):
    if output_format == "mkv":
        sub_codec = "srt"
    else:
        sub_codec = "mov_text"

    cmd = [
        "ffmpeg", "-y",
        "-i", str(input_video),
        "-i", str(srt_path),
        "-c", "copy",
        "-c:s", sub_codec,
        "-metadata:s:s:0", "language=eng",
        "-metadata:s:s:0", "title=English (Translated)",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: ffmpeg failed with exit code {result.returncode}")
        print(result.stderr[-500:] if len(result.stderr) > 500 else result.stderr)
        sys.exit(1)


def format_duration(seconds):
    if seconds < 60:
        return f"{seconds:.1f}s"
    m = int(seconds // 60)
    s = int(seconds % 60)
    if m < 60:
        return f"{m}m {s}s"
    h = int(m // 60)
    m = m % 60
    return f"{h}h {m}m {s}s"


def build_output_path(input_path, output_arg, output_format):
    if output_arg:
        return Path(output_arg)
    stem = input_path.stem
    return input_path.parent / f"{stem}_translated.{output_format}"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Translate video from any language to English subtitles.",
        epilog="Examples:\n"
               "  python translate_video.py movie.mp4\n"
               "  python translate_video.py lecture.mp4 -m large --keep-srt\n"
               "  python translate_video.py clip.mp4 --srt-only\n"
               "  python translate_video.py anime.mkv -o anime_eng.mkv",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help="Path to input video file")
    parser.add_argument("-o", "--output", help="Output video path (default: INPUT_translated.mkv)")
    parser.add_argument(
        "-m", "--model",
        choices=["tiny", "base", "small", "medium", "large"],
        default=None,
        help="Whisper model size (default: medium for GPU, small for CPU)",
    )
    parser.add_argument("--language", default=None, help="Force source language (default: auto-detect)")
    parser.add_argument("--keep-srt", action="store_true", help="Keep the .srt file after muxing")
    parser.add_argument("--srt-only", action="store_true", help="Only generate .srt, skip video muxing")
    parser.add_argument("--device", choices=["cuda", "cpu"], default=None, help="Force device (default: auto-detect)")
    parser.add_argument(
        "--output-format",
        choices=["mkv", "mp4"],
        default="mkv",
        help="Output container format (default: mkv)",
    )
    return parser.parse_args()


def load_whisper():
    try:
        import torch
        import whisper
        return torch, whisper
    except ImportError:
        print("Error: Required packages not installed.")
        print("Run: pip install openai-whisper")
        print("For GPU support, first run:")
        print("  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121")
        sys.exit(1)


def main():
    args = parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)

    if not args.srt_only:
        check_dependencies()

    torch, whisper = load_whisper()

    device = detect_device(torch, args.device)
    model_size = args.model or select_default_model(device)

    output_path = build_output_path(input_path, args.output, args.output_format)
    srt_path = input_path.with_suffix(".srt")

    print("=" * 50)
    print("Video Subtitle Translator")
    print("=" * 50)
    print(f"  Input:    {input_path}")
    print(f"  Model:    {model_size}")
    print(f"  Device:   {device}")
    if args.srt_only:
        print(f"  Output:   {srt_path} (SRT only)")
    else:
        print(f"  Output:   {output_path}")
        print(f"  Format:   {args.output_format.upper()}")
    print("=" * 50)
    print()

    total_start = time.time()

    # Step 1: Transcribe and translate
    print("[1/3] Transcribing and translating...")
    try:
        result = transcribe_and_translate(whisper, input_path, model_size, device, args.language)
    except torch.cuda.OutOfMemoryError:
        print()
        print("Error: GPU ran out of memory.")
        print(f"Try a smaller model:  python translate_video.py {args.input} -m small")
        print(f"Or use CPU:           python translate_video.py {args.input} --device cpu")
        sys.exit(1)

    detected_lang = result.get("language", "unknown")
    print(f"Detected language: {detected_lang}")
    print()

    # Step 2: Write SRT
    print("[2/3] Writing subtitle file...")
    segments = result["segments"]
    if not segments:
        print("Warning: No speech detected in the audio.")
        print("The video may be silent or the audio too quiet for Whisper to detect.")
        srt_path.write_text("", encoding="utf-8")
        segment_count = 0
    else:
        segment_count = write_srt(segments, srt_path)
    print(f"Written {segment_count} subtitle segments to {srt_path}")
    print()

    # Step 3: Mux into video
    if args.srt_only:
        print("[3/3] Skipping mux (--srt-only)")
    elif segment_count == 0:
        print("[3/3] Skipping mux (no subtitles to add)")
    else:
        print("[3/3] Muxing subtitles into video...")
        mux_subtitles(input_path, srt_path, output_path, args.output_format)
        print(f"Output saved to {output_path}")

        if not args.keep_srt:
            srt_path.unlink()

    total_time = time.time() - total_start

    print()
    print("=" * 50)
    print("Done!")
    print("=" * 50)
    print(f"  Language detected:  {detected_lang}")
    print(f"  Subtitle segments:  {segment_count}")
    print(f"  Processing time:    {format_duration(total_time)}")
    if args.srt_only:
        print(f"  SRT file:           {srt_path}")
    elif segment_count == 0:
        if args.keep_srt:
            print(f"  SRT file:           {srt_path} (empty, kept)")
        print("  No output video created (no speech detected).")
    else:
        print(f"  Output video:       {output_path}")
        if args.keep_srt:
            print(f"  SRT file:           {srt_path} (kept)")
        print()
        print("Tip: If subtitles don't appear, enable them in your video player.")
        print("     VLC: Subtitle menu > Sub Track > Track 1")
    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(130)
