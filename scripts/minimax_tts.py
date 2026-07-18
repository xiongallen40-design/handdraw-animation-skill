#!/usr/bin/env python3
"""Generate per-scene MiniMax narration without persisting credentials."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path


API_URL = "https://api.minimaxi.com/v1/t2a_v2"


def run(*args: str) -> str:
    result = subprocess.run(args, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def keychain_key() -> str:
    environment_key = os.environ.get("MINIMAX_API_KEY", "")
    if environment_key:
        return environment_key
    account = os.environ.get("USER", "")
    if not account:
        raise RuntimeError("USER is unavailable; cannot address the Keychain item")
    key = run("security", "find-generic-password", "-s", "minimax-api-key", "-a", account, "-w")
    if not key:
        raise RuntimeError("MiniMax Keychain item is empty")
    return key


def post_tts(key: str, payload: dict) -> dict:
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.load(response)
            status = result.get("base_resp", {})
            if status.get("status_code") != 0:
                raise RuntimeError(f"MiniMax returned {status.get('status_code')}: {status.get('status_msg')}")
            return result
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    raise AssertionError("unreachable")


def materialize(value: str, output: Path, *, binary_hex: bool) -> None:
    if value.startswith(("https://", "http://")):
        request = urllib.request.Request(value, headers={"User-Agent": "Codex-Media-Pipeline/1.0"})
        with urllib.request.urlopen(request, timeout=120) as response:
            output.write_bytes(response.read())
        return
    if binary_hex:
        try:
            output.write_bytes(bytes.fromhex(value))
        except ValueError as error:
            raise RuntimeError("MiniMax returned audio in an unsupported non-URL format") from error
        return
    if value.lstrip().startswith(("[", "{")):
        output.write_text(value)
        return
    try:
        output.write_bytes(bytes.fromhex(value))
    except ValueError as error:
        raise RuntimeError("MiniMax returned subtitles in an unsupported non-URL format") from error


def duration(path: Path) -> float:
    return float(run(
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ))


def normalize(source: Path, output: Path) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(source),
            "-af", "loudnorm=I=-18:TP=-1:LRA=7", "-ar", "48000", "-ac", "1",
            "-c:a", "pcm_s16le", str(output),
        ],
        check=True,
    )


def flatten_words(subtitles: list[dict]) -> list[dict]:
    words: list[dict] = []
    for segment in subtitles:
        for item in segment.get("timestamped_words", []):
            words.append({
                "word": item["word"],
                "start_s": round(float(item["time_begin"]) / 1000, 6),
                "end_s": round(float(item["time_end"]) / 1000, 6),
            })
    return words


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="Validate the request without calling MiniMax")
    args = parser.parse_args()

    root = args.project_root.resolve()
    request_path = args.request.resolve() if args.request else root / "audio_request.json"
    audio_dir = root / "assets/audio/segments"
    subtitle_dir = root / "assets/audio/subtitles"
    request_data = json.loads(request_path.read_text(encoding="utf-8"))
    required = {"model", "voice_id", "speed", "lines"}
    missing = sorted(required - request_data.keys())
    if missing:
        raise RuntimeError(f"audio request is missing: {', '.join(missing)}")
    if not isinstance(request_data["lines"], list) or not request_data["lines"]:
        raise RuntimeError("audio request lines must be a non-empty list")
    for index, line in enumerate(request_data["lines"], start=1):
        if not isinstance(line, dict) or not line.get("id") or not line.get("text"):
            raise RuntimeError(f"audio request line {index} must contain id and text")
    if args.dry_run:
        print(json.dumps({
            "provider": "minimax",
            "model": request_data["model"],
            "voice_id": request_data["voice_id"],
            "speed": request_data["speed"],
            "scene_count": len(request_data["lines"]),
            "request": str(request_path),
        }, ensure_ascii=False, indent=2))
        return
    key = keychain_key()
    audio_dir.mkdir(parents=True, exist_ok=True)
    subtitle_dir.mkdir(parents=True, exist_ok=True)

    voices = []
    for line in request_data["lines"]:
        scene_id = line["id"]
        payload = {
            "model": request_data["model"],
            "text": line["text"],
            "stream": False,
            "voice_setting": {
                "voice_id": request_data["voice_id"],
                "speed": request_data["speed"],
                "vol": 1,
                "pitch": 0,
            },
            "audio_setting": {
                "sample_rate": 32000,
                "bitrate": 128000,
                "format": "wav",
                "channel": 1,
            },
            "subtitle_enable": True,
            "subtitle_type": "word",
        }
        result = post_tts(key, payload)
        raw_audio = audio_dir / f"{scene_id}-raw.wav"
        final_audio = audio_dir / f"{scene_id}.wav"
        subtitle_path = subtitle_dir / f"{scene_id}.json"
        materialize(result["data"]["audio"], raw_audio, binary_hex=True)
        materialize(result["data"]["subtitle_file"], subtitle_path, binary_hex=False)
        normalize(raw_audio, final_audio)
        raw_audio.unlink()
        subtitles = json.loads(subtitle_path.read_text())
        voice_duration = duration(final_audio)
        voices.append({
            "id": scene_id,
            "text": line["text"],
            "path": str(final_audio.relative_to(root)),
            "subtitle_path": str(subtitle_path.relative_to(root)),
            "duration_s": round(voice_duration, 6),
            "words": flatten_words(subtitles),
        })
        print(f"{scene_id}: {voice_duration:.3f}s · {len(voices[-1]['words'])} timed tokens")

    transition_s = 0.35
    audio_offset_s = 0.18
    visual_tail_s = 0.55
    scenes = []
    current_start = 0.0
    for index, voice in enumerate(voices):
        scene_duration = round(voice["duration_s"] + visual_tail_s, 6)
        audio_start = round(current_start + audio_offset_s, 6)
        scenes.append({
            "id": voice["id"],
            "start": round(current_start, 6),
            "duration": scene_duration,
            "end": round(current_start + scene_duration, 6),
            "audio_start": audio_start,
            "audio_duration": voice["duration_s"],
            "audio_end": round(audio_start + voice["duration_s"], 6),
            "transition_in": 0 if index == 0 else transition_s,
        })
        current_start += scene_duration - transition_s

    timing = {
        "fps": 30,
        "width": 1080,
        "height": 1920,
        "transition_s": transition_s,
        "audio_offset_s": audio_offset_s,
        "visual_tail_s": visual_tail_s,
        "video_duration": round(scenes[-1]["end"], 6),
        "scenes": scenes,
    }
    audio_meta = {
        "provider": "minimax",
        "model": request_data["model"],
        "voice_id": request_data["voice_id"],
        "speed": request_data["speed"],
        "target_loudness_lufs": -18,
        "total_voice_duration_s": round(sum(item["duration_s"] for item in voices), 6),
        "voices": voices,
    }
    (root / "audio_meta.json").write_text(
        json.dumps(audio_meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (root / "timing.json").write_text(
        json.dumps(timing, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "voice": request_data["voice_id"],
        "total_voice_duration_s": audio_meta["total_voice_duration_s"],
        "video_duration_s": timing["video_duration"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
