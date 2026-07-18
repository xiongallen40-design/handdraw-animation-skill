#!/usr/bin/env python3
"""Validate stickman semantic-layer measurement JSON files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


DIRECTIONS = {
    "top-to-bottom",
    "bottom-to-top",
    "left-to-right",
    "right-to-left",
}


def fail(errors: list[str], path: Path, message: str) -> None:
    errors.append(f"{path}: {message}")


def validate_file(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"{path}: cannot read JSON: {error}"]

    width = data.get("width")
    height = data.get("height")
    if not isinstance(width, int) or width <= 0:
        fail(errors, path, "width must be a positive integer")
    if not isinstance(height, int) or height <= 0:
        fail(errors, path, "height must be a positive integer")
    if errors:
        return errors

    background = data.get("background_rgb")
    if not (
        isinstance(background, list)
        and len(background) == 3
        and all(isinstance(value, int) and 0 <= value <= 255 for value in background)
    ):
        fail(errors, path, "background_rgb must contain three integers from 0 to 255")

    regions = data.get("regions")
    if not isinstance(regions, list) or not regions:
        fail(errors, path, "regions must be a non-empty list")
        return errors

    seen_ids: set[str] = set()
    seen_orders: set[int] = set()
    project_root = path.parent.parent
    for index, region in enumerate(regions, start=1):
        label = f"region[{index}]"
        if not isinstance(region, dict):
            fail(errors, path, f"{label} must be an object")
            continue

        region_id = region.get("id")
        if not isinstance(region_id, str) or not region_id:
            fail(errors, path, f"{label}.id must be a non-empty string")
        elif region_id in seen_ids:
            fail(errors, path, f"duplicate region id: {region_id}")
        else:
            seen_ids.add(region_id)

        order = region.get("order")
        if not isinstance(order, int) or order < 1:
            fail(errors, path, f"{label}.order must be a positive integer")
        elif order in seen_orders:
            fail(errors, path, f"duplicate region order: {order}")
        else:
            seen_orders.add(order)

        direction = region.get("direction")
        if direction not in DIRECTIONS:
            fail(errors, path, f"{label}.direction must be one of {sorted(DIRECTIONS)}")

        start = region.get("start_pct")
        end = region.get("end_pct")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            fail(errors, path, f"{label} start_pct/end_pct must be numbers")
        elif not (0 <= float(start) < float(end) <= 1):
            fail(errors, path, f"{label} must satisfy 0 <= start_pct < end_pct <= 1")

        box = region.get("tight_box")
        if not (
            isinstance(box, list)
            and len(box) == 4
            and all(isinstance(value, int) for value in box)
        ):
            fail(errors, path, f"{label}.tight_box must contain four integers")
        else:
            x0, y0, x1, y1 = box
            if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
                fail(errors, path, f"{label}.tight_box is outside the {width}x{height} canvas")

        layer = region.get("layer")
        if not isinstance(layer, str) or not layer:
            fail(errors, path, f"{label}.layer must be a non-empty path")
        elif not (project_root / layer).is_file():
            fail(errors, path, f"{label}.layer does not exist: {layer}")

    coverage = data.get("final_coverage_ratio")
    if coverage is not None and float(coverage) < 1.0:
        fail(errors, path, f"final_coverage_ratio is {coverage}, expected 1.0")
    changed = data.get("ink_reconstruction_changed_pixels")
    if changed is not None and int(changed) != 0:
        fail(errors, path, f"ink_reconstruction_changed_pixels is {changed}, expected 0")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path, help="Measurement JSON file or directory")
    args = parser.parse_args()
    paths = [args.path] if args.path.is_file() else sorted(args.path.glob("scene-*.json"))
    if not paths:
        print(f"No scene measurement JSON files found at {args.path}", file=sys.stderr)
        return 2

    errors = [error for path in paths for error in validate_file(path)]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"PASS: {len(paths)} measurement file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
