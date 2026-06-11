"""
Stitch two video clips into one vertical (9:16 — 1080x1920) MP4 with a crossfade transition.
Uses the FFmpeg binary bundled with imageio-ffmpeg (no system install required).

Usage:
    python tools/compose_video.py clip_a.mp4 clip_b.mp4 output.mp4
    python tools/compose_video.py clip_a.mp4 clip_b.mp4 output.mp4 --fade 0.5
"""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TARGET_W = 1080
TARGET_H = 1920  # 9:16


def _has_audio(path: str) -> bool:
    """Return True if the clip contains an audio stream."""
    import re
    result = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True)
    return bool(re.search(r"Stream #\d+:\d+.*Audio:", result.stderr))


def _get_duration(path: str) -> float:
    """Parse clip duration from FFmpeg stderr (no ffprobe required)."""
    import re
    result = subprocess.run(
        [FFMPEG, "-i", path],
        capture_output=True, text=True,
        # FFmpeg exits non-zero when given just -i (no output), that's expected
    )
    # stderr contains: "Duration: HH:MM:SS.ss,"
    match = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", result.stderr)
    if not match:
        raise RuntimeError(f"Could not parse duration from {path}. FFmpeg output:\n{result.stderr}")
    h, m, s = int(match.group(1)), int(match.group(2)), float(match.group(3))
    return h * 3600 + m * 60 + s


def _scale_pad_filter(label_in: str, label_out: str) -> str:
    """Scale to fit 1080x1920, pad remaining area to black, set SAR."""
    return (
        f"[{label_in}]scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=decrease,"
        f"pad={TARGET_W}:{TARGET_H}:(ow-iw)/2:(oh-ih)/2,setsar=1[{label_out}]"
    )


def compose_video(clip_paths: list[str], output_path: str, fade_duration: float = 0.5) -> str:
    """
    Stitch clips into a single vertical MP4 with crossfade between each pair.

    Args:
        clip_paths:     List of input .mp4 paths (at least 2).
        output_path:    Destination .mp4 path.
        fade_duration:  Length of crossfade transition in seconds.

    Returns:
        output_path on success.
    """
    if len(clip_paths) < 2:
        raise ValueError("Need at least 2 clips to compose.")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # ── Build FFmpeg complex filtergraph ──────────────────────────────────────
    # For N clips: scale/pad each → xfade between consecutive pairs → audio concat
    inputs = []
    for p in clip_paths:
        inputs += ["-i", p]

    n = len(clip_paths)
    filter_parts: list[str] = []

    # Scale + pad every clip to 1080x1920
    for i in range(n):
        filter_parts.append(_scale_pad_filter(f"{i}:v", f"v{i}"))

    # Get clip durations and audio presence
    durations: list[float] = []
    has_audio: list[bool] = []
    for p in clip_paths:
        durations.append(_get_duration(p))
        has_audio.append(_has_audio(p))

    # For clips without audio, inject silence of matching duration
    audio_labels: list[str] = []
    for i, (path, dur, audio) in enumerate(zip(clip_paths, durations, has_audio)):
        if audio:
            audio_labels.append(f"[{i}:a]")
        else:
            label = f"sil{i}"
            filter_parts.append(
                f"aevalsrc=0:s=44100:c=stereo:d={dur:.3f}[{label}]"
            )
            audio_labels.append(f"[{label}]")

    # Build xfade chain: v0 + v1 → xf1, xf1 + v2 → xf2, ...
    xfade_in = "v0"
    cumulative_offset = 0.0
    for i in range(1, n):
        cumulative_offset += durations[i - 1] - fade_duration
        label_out = f"xf{i}" if i < n - 1 else "vout"
        filter_parts.append(
            f"[{xfade_in}][v{i}]xfade=transition=fade:duration={fade_duration}"
            f":offset={cumulative_offset:.3f}[{label_out}]"
        )
        xfade_in = f"xf{i}"

    # Concat all audio streams (real or synthesised silence)
    filter_parts.append(f"{''.join(audio_labels)}concat=n={n}:v=0:a=1[aout]")

    filtergraph = ";".join(filter_parts)

    cmd = [
        FFMPEG, "-y",
        *inputs,
        "-filter_complex", filtergraph,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "22",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        output_path,
    ]

    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"FFmpeg compose failed (exit {result.returncode}):\n"
            f"{result.stderr.decode(errors='replace')[-3000:]}"
        )
    size = Path(output_path).stat().st_size
    print(f"Composed video: {output_path} ({size:,} bytes)")
    return output_path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("clips", nargs="+", help="Input clip paths")
    parser.add_argument("output", help="Output MP4 path")
    parser.add_argument("--fade", type=float, default=0.5, help="Crossfade duration (seconds)")
    args = parser.parse_args()

    # Last positional arg is output; rest are clips
    all_args = args.clips + [args.output]
    *clip_args, out_arg = all_args
    compose_video(clip_args, out_arg, fade_duration=args.fade)
