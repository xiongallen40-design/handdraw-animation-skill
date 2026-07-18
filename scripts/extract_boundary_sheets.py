#!/usr/bin/env python3
"""Extract the first 1.1 seconds of every scene from a delivery MP4 as contact sheets."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--timing", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--window", type=float, default=1.1)
    parser.add_argument("--sample-fps", type=float, default=10.0)
    parser.add_argument("--columns", type=int, default=4)
    parser.add_argument("--thumb-width", type=int, default=270)
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        print("ffmpeg is required", file=sys.stderr)
        return 2
    if not args.video.is_file() or not args.timing.is_file():
        print("video and timing files must exist", file=sys.stderr)
        return 2

    timing = json.loads(args.timing.read_text(encoding="utf-8"))
    scenes = timing.get("scenes", [])
    if not scenes:
        print("timing JSON has no scenes", file=sys.stderr)
        return 2

    args.output.mkdir(parents=True, exist_ok=True)
    frame_count = int(round(args.window * args.sample_fps)) + 1
    rows = (frame_count + args.columns - 1) // args.columns
    duration = args.window + 1 / args.sample_fps
    outputs: list[str] = []
    for index, scene in enumerate(scenes, start=1):
        scene_id = str(scene.get("id", f"scene-{index:02d}"))
        start = float(scene["start"])
        output = args.output / f"{scene_id}-first-{args.window:.1f}s.png"
        vf = (
            f"fps={args.sample_fps},"
            f"scale={args.thumb_width}:-2:flags=lanczos,"
            f"tile={args.columns}x{rows}:nb_frames={frame_count}:padding=8:margin=8:color=white"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-ss", f"{start:.6f}",
                "-i", str(args.video), "-t", f"{duration:.6f}",
                "-vf", vf, "-frames:v", "1", str(output),
            ],
            check=True,
        )
        outputs.append(str(output))

    manifest = {
        "video": str(args.video.resolve()),
        "timing": str(args.timing.resolve()),
        "window_seconds": args.window,
        "sample_fps": args.sample_fps,
        "frames_per_scene": frame_count,
        "scene_count": len(scenes),
        "outputs": outputs,
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"PASS: {len(outputs)} scene boundary sheet(s), {frame_count} frames each")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
