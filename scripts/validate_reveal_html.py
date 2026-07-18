#!/usr/bin/env python3
"""Reject semantic reveal HTML that can flash its complete image on frame zero."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


IMG_RE = re.compile(r"<img\b[^>]*\bclass=[\"'][^\"']*\bink-layer\b[^\"']*[\"'][^>]*>", re.I)
ID_RE = re.compile(r"\bid=[\"']([^\"']+)[\"']", re.I)
CLASS_RE = re.compile(r"\bclass=[\"']([^\"']+)[\"']", re.I)
ATTR_RE = re.compile(r"\b(data-start|data-duration|data-track-index)=[\"'][^\"']+[\"']", re.I)
FROM_TO_RE = re.compile(r"tl\.fromTo\((.*?)\n\s*\);", re.S)
INSET_RE = re.compile(
    r"clipPath\s*:\s*[\"']inset\(\s*([\d.]+)%\s+([\d.]+)%\s+([\d.]+)%\s+([\d.]+)%\s*\)[\"']"
)


def validate_file(path: Path) -> tuple[int, list[str]]:
    text = path.read_text(encoding="utf-8")
    images = IMG_RE.findall(text)
    if not images:
        return 0, []

    errors: list[str] = []
    blocks = FROM_TO_RE.findall(text)
    for tag in images:
        id_match = ID_RE.search(tag)
        element_id = id_match.group(1) if id_match else "<missing-id>"
        class_match = CLASS_RE.search(tag)
        classes = set(class_match.group(1).split()) if class_match else set()
        if "clip" not in classes:
            errors.append(f"{path}: #{element_id} is ink-layer but not clip")
        present_attrs = {match.group(1) for match in ATTR_RE.finditer(tag)}
        missing = {"data-start", "data-duration", "data-track-index"} - present_attrs
        if missing:
            errors.append(f"{path}: #{element_id} missing {', '.join(sorted(missing))}")
        if not id_match:
            errors.append(f"{path}: ink-layer is missing id")
            continue

        matching = [block for block in blocks if f'#{element_id}' in block]
        if not matching:
            errors.append(f"{path}: #{element_id} has no tl.fromTo reveal")
            continue
        block = matching[0]
        if re.search(r"immediateRender\s*:\s*false", block):
            errors.append(f"{path}: #{element_id} reveal uses immediateRender:false")
        inset = INSET_RE.search(block)
        if not inset:
            errors.append(f"{path}: #{element_id} reveal has no parseable initial inset clipPath")
            continue
        top, right, bottom, left = map(float, inset.groups())
        if top + bottom < 99.9 and left + right < 99.9:
            errors.append(
                f"{path}: #{element_id} initial clip is not zero-area "
                f"(vertical={top + bottom:.3f}%, horizontal={left + right:.3f}%)"
            )
    return len(images), errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path, help="HTML file or directory")
    args = parser.parse_args()
    paths = [args.path] if args.path.is_file() else sorted(args.path.rglob("*.html"))
    if not paths:
        print(f"No HTML files found at {args.path}", file=sys.stderr)
        return 2

    total = 0
    errors: list[str] = []
    for path in paths:
        count, file_errors = validate_file(path)
        total += count
        errors.extend(file_errors)
    if total == 0:
        print("No ink-layer images found", file=sys.stderr)
        return 2
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"PASS: {total} semantic reveal layer(s) across {len(paths)} HTML file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
