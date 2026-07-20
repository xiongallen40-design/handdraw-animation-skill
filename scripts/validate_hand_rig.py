#!/usr/bin/env python3
"""Validate hand sprite geometry and bottom-entry rig metadata."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Pillow is required: python3 -m pip install pillow") from exc


EDGES = {"top", "right", "bottom", "left"}
ENTRY_EDGES = EDGES | {"bottom-right", "bottom-left"}


def anchor(value: object, name: str) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} must be [x, y]")
    x, y = value
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        raise ValueError(f"{name} values must be numbers")
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise ValueError(f"{name} values must be normalized to 0..1")
    return float(x), float(y)


def alpha_near(alpha: Image.Image, point: tuple[int, int], radius: int = 5) -> int:
    x, y = point
    box = (
        max(0, x - radius),
        max(0, y - radius),
        min(alpha.width, x + radius + 1),
        min(alpha.height, y + radius + 1),
    )
    return alpha.crop(box).getextrema()[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rig", type=Path)
    args = parser.parse_args()

    rig_path = args.rig.expanduser().resolve()
    data = json.loads(rig_path.read_text(encoding="utf-8"))
    errors: list[str] = []

    asset_value = data.get("asset")
    if not isinstance(asset_value, str) or not asset_value:
        errors.append("asset must be a non-empty path")
        asset_path = rig_path
    else:
        candidate = Path(asset_value).expanduser()
        asset_path = candidate if candidate.is_absolute() else (rig_path.parent / candidate)
        asset_path = asset_path.resolve()
        if not asset_path.is_file():
            errors.append(f"asset not found: {asset_path}")

    handedness = data.get("handedness")
    if handedness not in {"right", "left"}:
        errors.append("handedness must be right or left")

    entry_edge = data.get("entry_edge")
    if entry_edge not in ENTRY_EDGES:
        errors.append(f"entry_edge must be one of {sorted(ENTRY_EDGES)}")

    asset_edge = data.get("forearm_asset_edge")
    if asset_edge not in EDGES:
        errors.append(f"forearm_asset_edge must be one of {sorted(EDGES)}")

    override = data.get("override_reason")
    if entry_edge in {"top", "left", "right"} and not override:
        errors.append("side/top entry requires a non-empty override_reason")
    if handedness == "right" and entry_edge == "bottom-left" and not override:
        errors.append("right hand bottom-left entry requires override_reason")
    if handedness == "left" and entry_edge == "bottom-right" and not override:
        errors.append("left hand bottom-right entry requires override_reason")

    entry_frames = data.get("entry_frames")
    if not isinstance(entry_frames, int) or not 8 <= entry_frames <= 16:
        errors.append("entry_frames must be an integer from 8 to 16 at 30fps")

    width_ratio = data.get("render_width_ratio")
    if not isinstance(width_ratio, (int, float)) or not 0.30 <= width_ratio <= 0.45:
        if not override:
            errors.append("render_width_ratio must be 0.30..0.45 unless override_reason is set")

    tolerance = data.get("nib_ink_tolerance_px", 4)
    if not isinstance(tolerance, (int, float)) or not 0 < tolerance <= 4:
        errors.append("nib_ink_tolerance_px must be >0 and <=4")

    try:
        nib = anchor(data.get("nib_anchor"), "nib_anchor")
        forearm = anchor(data.get("forearm_exit_anchor"), "forearm_exit_anchor")
    except ValueError as exc:
        errors.append(str(exc))
        nib = (0.0, 0.0)
        forearm = (0.0, 0.0)

    if asset_path.is_file():
        with Image.open(asset_path) as image:
            if "A" not in image.getbands():
                errors.append("asset must contain an alpha channel")
            else:
                alpha = image.getchannel("A")
                width, height = image.size
                nib_px = (round(nib[0] * (width - 1)), round(nib[1] * (height - 1)))
                forearm_px = (round(forearm[0] * (width - 1)), round(forearm[1] * (height - 1)))
                if alpha_near(alpha, nib_px) < 32:
                    errors.append(f"nib_anchor has no opaque subject nearby: {nib_px}")
                if alpha_near(alpha, forearm_px) < 32:
                    errors.append(f"forearm_exit_anchor has no opaque subject nearby: {forearm_px}")

                edge_distance = {
                    "top": forearm_px[1],
                    "right": width - 1 - forearm_px[0],
                    "bottom": height - 1 - forearm_px[1],
                    "left": forearm_px[0],
                }.get(asset_edge, math.inf)
                if edge_distance > 2:
                    errors.append(f"forearm_exit_anchor is {edge_distance}px from {asset_edge}; maximum is 2px")

                bbox = alpha.getbbox()
                if bbox is None:
                    errors.append("asset alpha is fully transparent")
                else:
                    touches = {
                        "top": bbox[1] == 0,
                        "right": bbox[2] == width,
                        "bottom": bbox[3] == height,
                        "left": bbox[0] == 0,
                    }
                    if asset_edge in touches and not touches[asset_edge]:
                        errors.append(f"opaque forearm does not reach asset {asset_edge} edge; alpha bbox={bbox}")

    dx = forearm[0] - nib[0]
    dy = forearm[1] - nib[1]
    angle = math.degrees(math.atan2(dy, dx)) % 360
    if handedness == "right" and not 25 <= angle <= 70 and not override:
        errors.append(f"right-hand nib→forearm angle must be 25..70°, got {angle:.1f}°")
    if handedness == "left" and not 110 <= angle <= 155 and not override:
        errors.append(f"left-hand nib→forearm angle must be 110..155°, got {angle:.1f}°")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    print(
        "PASS: "
        f"{asset_path.name}; handedness={handedness}; entry_edge={entry_edge}; "
        f"entry_frames={entry_frames}; angle={angle:.1f}°; width_ratio={float(width_ratio):.2f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
