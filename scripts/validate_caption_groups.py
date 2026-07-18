#!/usr/bin/env python3
"""Validate caption groups for overlaps, empty cards, and likely orphan chunks."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


ORPHAN = re.compile(r"^[，。！？；：、的了呢吗吧啊呀]+$")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("caption_groups")
    args = parser.parse_args()

    path = Path(args.caption_groups).expanduser().resolve()
    groups = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(groups, list):
        raise SystemExit("caption groups must be a JSON list")

    errors: list[str] = []
    normalized = []
    for index, group in enumerate(groups):
        text = str(group.get("text", "")).strip()
        try:
            start = float(group["start"])
            end = float(group["end"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"group {index}: invalid start/end")
            continue
        if not text:
            errors.append(f"group {index}: empty caption")
        if ORPHAN.fullmatch(text):
            errors.append(f"group {index}: likely orphan caption {text!r}")
        if end <= start:
            errors.append(f"group {index}: non-positive duration {start:.6f}..{end:.6f}")
        normalized.append((start, end, index, text))

    normalized.sort()
    for previous, current in zip(normalized, normalized[1:]):
        if previous[1] > current[0] + 1e-9:
            errors.append(
                f"overlap: group {previous[2]} ends {previous[1]:.6f}, "
                f"group {current[2]} starts {current[0]:.6f}"
            )

    if errors:
        print("caption validation: FAIL")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)

    print(f"caption validation: PASS ({len(groups)} groups, 0 overlaps)")


if __name__ == "__main__":
    main()
