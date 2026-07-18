#!/usr/bin/env python3
"""Enforce two approval gates and final video-plus-cover delivery."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


STATE_NAME = ".handdraw-workflow.json"
GATES = ("script-masters", "sample-15s")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def state_path(project_root: str) -> Path:
    return Path(project_root).expanduser().resolve() / STATE_NAME


def blank_state() -> dict:
    return {
        "version": 2,
        "skill": "handdraw-animation",
        "phase": "intake",
        "updated_at": now(),
        "gates": {
            gate: {
                "status": "not-requested",
                "artifacts": [],
                "requested_at": None,
                "decided_at": None,
                "note": None,
            }
            for gate in GATES
        },
        "delivery": {
            "status": "not-complete",
            "artifacts": [],
            "cover": None,
            "completed_at": None,
            "note": None,
        },
    }


def load(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"state missing: {path}; run init first")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("skill") != "handdraw-animation":
        raise SystemExit(f"unexpected state file: {path}")
    return data


def save(path: Path, data: dict) -> None:
    data["updated_at"] = now()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize_artifacts(project: Path, values: list[str]) -> list[str]:
    normalized = []
    missing = []
    for value in values:
        candidate = Path(value).expanduser()
        if not candidate.is_absolute():
            candidate = project / candidate
        candidate = candidate.resolve()
        if not candidate.exists():
            missing.append(str(candidate))
        normalized.append(str(candidate))
    if missing:
        raise SystemExit("missing review artifacts:\n" + "\n".join(missing))
    return normalized


def phase_for(data: dict) -> str:
    if data.get("delivery", {}).get("status") == "complete":
        return "complete"
    first = data["gates"]["script-masters"]["status"]
    second = data["gates"]["sample-15s"]["status"]
    if second == "approved":
        return "ready-for-full-video"
    if second == "pending":
        return "awaiting-sample-approval"
    if second == "rejected":
        return "revising-sample"
    if first == "approved":
        return "ready-for-sample"
    if first == "pending":
        return "awaiting-script-masters-approval"
    if first == "rejected":
        return "revising-script-masters"
    return "intake"


def command_init(args: argparse.Namespace) -> None:
    project = Path(args.project_root).expanduser().resolve()
    project.mkdir(parents=True, exist_ok=True)
    path = project / STATE_NAME
    if path.exists():
        print(f"existing state preserved: {path}")
        print(json.dumps(load(path), ensure_ascii=False, indent=2))
        return
    data = blank_state()
    save(path, data)
    print(f"created: {path}")


def command_status(args: argparse.Namespace) -> None:
    data = load(state_path(args.project_root))
    print(json.dumps(data, ensure_ascii=False, indent=2))


def command_request_review(args: argparse.Namespace) -> None:
    path = state_path(args.project_root)
    data = load(path)
    if args.gate == "sample-15s" and data["gates"]["script-masters"]["status"] != "approved":
        raise SystemExit("cannot request sample review before script-masters approval")
    artifacts = normalize_artifacts(path.parent, args.artifact)
    gate = data["gates"][args.gate]
    gate.update(
        {
            "status": "pending",
            "artifacts": artifacts,
            "requested_at": now(),
            "decided_at": None,
            "note": args.note,
        }
    )
    if args.gate == "script-masters":
        data["gates"]["sample-15s"] = blank_state()["gates"]["sample-15s"]
    data["phase"] = phase_for(data)
    save(path, data)
    print(f"review requested: {args.gate}")


def command_decide(args: argparse.Namespace, status: str) -> None:
    path = state_path(args.project_root)
    data = load(path)
    gate = data["gates"][args.gate]
    if gate["status"] != "pending":
        raise SystemExit(f"gate {args.gate} is {gate['status']}, not pending")
    if not args.note.strip():
        raise SystemExit("--note must summarize the user's explicit decision")
    gate["status"] = status
    gate["decided_at"] = now()
    gate["note"] = args.note.strip()
    if args.gate == "script-masters" and status == "rejected":
        data["gates"]["sample-15s"] = blank_state()["gates"]["sample-15s"]
    data["phase"] = phase_for(data)
    save(path, data)
    print(f"{args.gate}: {status}")


def command_require(args: argparse.Namespace) -> None:
    data = load(state_path(args.project_root))
    required = ["script-masters"] if args.stage == "sample" else list(GATES)
    blocked = [gate for gate in required if data["gates"][gate]["status"] != "approved"]
    if blocked:
        details = ", ".join(f"{gate}={data['gates'][gate]['status']}" for gate in blocked)
        raise SystemExit(f"blocked: {args.stage} requires explicit approval; {details}")
    print(f"allowed: {args.stage}")


def command_complete(args: argparse.Namespace) -> None:
    path = state_path(args.project_root)
    data = load(path)
    blocked = [gate for gate in GATES if data["gates"][gate]["status"] != "approved"]
    if blocked:
        details = ", ".join(f"{gate}={data['gates'][gate]['status']}" for gate in blocked)
        raise SystemExit(f"blocked: completion requires both approvals; {details}")
    artifacts = normalize_artifacts(path.parent, args.artifact)
    cover = normalize_artifacts(path.parent, [args.cover])[0]
    if Path(cover).suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise SystemExit(f"cover must be a PNG, JPEG, or WebP image: {cover}")
    data["delivery"] = {
        "status": "complete",
        "artifacts": artifacts,
        "cover": cover,
        "completed_at": now(),
        "note": args.note.strip(),
    }
    data["phase"] = "complete"
    save(path, data)
    print("workflow complete")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("init", "status"):
        child = sub.add_parser(name)
        child.add_argument("--project-root", required=True)

    review = sub.add_parser("request-review")
    review.add_argument("--project-root", required=True)
    review.add_argument("--gate", required=True, choices=GATES)
    review.add_argument("--artifact", action="append", required=True)
    review.add_argument("--note", default="")

    for name in ("approve", "reject"):
        child = sub.add_parser(name)
        child.add_argument("--project-root", required=True)
        child.add_argument("--gate", required=True, choices=GATES)
        child.add_argument("--note", required=True)

    require = sub.add_parser("require")
    require.add_argument("--project-root", required=True)
    require.add_argument("--stage", required=True, choices=("sample", "full"))

    complete = sub.add_parser("complete")
    complete.add_argument("--project-root", required=True)
    complete.add_argument("--artifact", action="append", required=True)
    complete.add_argument("--cover", required=True)
    complete.add_argument("--note", default="")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "init":
        command_init(args)
    elif args.command == "status":
        command_status(args)
    elif args.command == "request-review":
        command_request_review(args)
    elif args.command == "approve":
        command_decide(args, "approved")
    elif args.command == "reject":
        command_decide(args, "rejected")
    elif args.command == "require":
        command_require(args)
    elif args.command == "complete":
        command_complete(args)
    else:
        raise SystemExit(f"unsupported command: {args.command}")


if __name__ == "__main__":
    main()
