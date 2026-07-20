**English** | [简体中文](README.zh-CN.md)

# Handdraw Animation Skill

Turn a voiceover script, scene master images, character or object references, existing narration, or an existing video project into a hand-drawn explainer animation with a real drawing hand, semantic reveal mapping, captions, voiceover, and a matching platform cover.

This is deliberately not a fully autonomous video generator. The workflow stops at two critical approval gates so the user can judge the script, artwork, motion, voice, and captions before more production work begins.

## What problem it solves

Many so-called hand-drawn animations are only complete images fading in one after another. Sometimes a hand moves mechanically across the frame while artwork appears somewhere else.

This skill enforces a different contract:

- Every scene begins on blank paper.
- The approved master image remains static; only semantic masks are animated.
- New ink appears only where the pen tip travels.
- The hand and reveal mask share the same path and time progress.
- A two-anchor hand rig keeps both the pen tip and the off-screen body source physically coherent. Right hands enter from the bottom or bottom-right by default; left hands mirror this behavior.
- Entry and exit are solved from `forearm_exit_anchor + entry_edge`, not a fixed left-side offset. At 30fps, first contact takes 8–16 frames.
- Finished strokes persist instead of appearing, turning white, and being painted again.
- Every reveal region corresponds to the current spoken idea.
- The workflow cannot continue past a human approval gate without explicit approval.

## Different from the Stickman Animation Skill

`handdraw-animation` and `stickman-animation` are separate skills.

| Skill | Default visual | Best for |
|---|---|---|
| `handdraw-animation` | Polished scene-specific master illustrations, including people, animals, objects, cartoons, diagrams, and complex scenes | Videos that need higher visual quality, designed compositions, and realistic hand-drawn mapping |
| `stickman-animation` | A default black stick figure or a simplified user-provided subject | Simpler stick-figure explainer animations |

The hand-drawn skill never falls back to the default black stick figure and does not modify stickman projects.

## Workflow

```text
Inventory user-provided assets
    ↓
Segment and prepare the scene-by-scene voiceover script
    ↓
Generate or organize every scene master image
    ↓
[Gate A] User reviews the complete script and all master images
    ↓ approved
Generate final voiceover, word timestamps, and semantic mapping
    ↓
Produce a real 12–15 second sample
    ↓
[Gate B] User reviews motion, art, voice, and captions
    ↓ approved
Extend the approved standard to every scene
    ↓
Assemble, caption, render, and run internal QC
    ↓
Generate and verify the matching platform cover
    ↓
Final video + cover
```

### Gate A: script and master images

After all scene scripts and master images are ready, the agent must stop and present:

- The complete scene-by-scene voiceover script.
- Every scene master image.
- The mapping between semantic objects and spoken keywords.
- A contact sheet or individually viewable master images.
- The selected hand rig card with the pen-tip anchor, forearm-exit anchor, direction arrow, and center/corner previews.

Final narration, semantic mapping, and sample animation may begin only after explicit user approval.

### Gate B: 15-second sample

The sample must use final master images, final narration, real word timestamps, final captions, the real hand asset, and the production reveal implementation. Placeholder motion does not count.

The user reviews:

- Whether the pen tip follows the new ink.
- Whether the hand includes tremor, hesitation, retracing, lifting, and travel.
- Whether the forearm remains connected to the configured bottom edge or lower corner instead of floating inside the frame.
- Whether each object matches the current spoken idea.
- Whether each new scene begins on blank paper.
- Whether the master art, voice, and captions are good enough.

The agent may scale production to the full video only after explicit approval.

### Final cover

After the final MP4 passes internal QC, the skill produces one cover for the primary publishing platform. The fixed visual system uses warm ivory paper, pen-and-ink illustration, one restrained accent color, a strong headline, and generous whitespace. The headline and illustration must come from the current video; the bundled reference is a style guide, not a content template.

The default is a 3:4 Douyin cover. A Bilibili-first project uses 16:9 unless the user specifies another format. The workflow cannot be marked complete until the cover text, ratio, thumbnail readability, and file path are verified.

## Supported user-provided assets

The skill inventories what already exists and generates only what is missing.

| Available input | Behavior |
|---|---|
| Article or topic only | Rewrite for narration, segment scenes, and create master images |
| Complete voiceover script | Preserve the argument; make only necessary segmentation or spoken-language edits |
| Some master images | Reuse acceptable images and create only missing scenes |
| All master images | Audit consistency and mappability before changing anything |
| Subject reference image | Preserve its identifying features across all scenes |
| Existing narration | Reuse it and read or derive word-level timing |
| Reference video | Analyze its motion behavior without copying unrelated assets |
| Existing video project | Restore the current stage and make the minimum necessary changes |

Assets uploaded or explicitly selected for the current request always take priority. The skill must not borrow characters, images, voices, or hands from unrelated older projects.

When neither the request nor the current project supplies a usable hand, the repository includes an optional default C-style low side-grip marker hand. Copy the asset and rig into the project, keep the bundled originals unchanged, and include its rig card in Gate A. A user-selected hand always takes priority.

## Installation

### One source shared by multiple agents (recommended)

```bash
mkdir -p ~/.agents/skills ~/.codex/skills ~/.claude/skills ~/.hermes/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.agents/skills/handdraw-animation

ln -s ~/.agents/skills/handdraw-animation ~/.codex/skills/handdraw-animation
ln -s ~/.agents/skills/handdraw-animation ~/.claude/skills/handdraw-animation
ln -s ~/.agents/skills/handdraw-animation ~/.hermes/skills/handdraw-animation
```

Do not overwrite an existing file or directory at one of these target paths. Inspect and preserve the old installation first.

### Install for one agent only

Codex:

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.codex/skills/handdraw-animation
```

Claude Code:

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.claude/skills/handdraw-animation
```

Hermes:

```bash
mkdir -p ~/.hermes/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.hermes/skills/handdraw-animation
```

## Usage

```text
Use handdraw-animation to turn this script into a horizontal hand-drawn video.
I have attached a subject reference. Finish the scene scripts and all master images,
then wait for my approval before producing the sample.
```

```text
Use handdraw-animation. The script and the first four scene masters are complete.
Reuse them, create only the missing masters, and submit the full Gate A review package.
```

```text
Continue this existing hand-drawn project. Read .handdraw-workflow.json first
and tell me which approval gate is currently blocking progress.
```

In Codex, the skill can also be invoked explicitly:

```text
Use $handdraw-animation with the master images and voiceover script I attached.
```

## Persistent approval state

The project-level `.handdraw-workflow.json` records progress across agents and sessions.

- `awaiting-script-masters-approval`: waiting for Gate A.
- `ready-for-sample`: the sample may be produced.
- `awaiting-sample-approval`: waiting for Gate B.
- `ready-for-full-video`: full production may begin.
- `complete`: the final video, internal QC, and platform cover are complete.

Codex, Claude Code, and Hermes can resume the same workflow from this state file.

## Motion quality contract

- A visual may lead its keyword by 0–350 ms but should not noticeably lag.
- Reveal paths use roughly 2–3 px of controlled roughness.
- Starts and endings are slightly slower, with natural hesitation in the middle.
- The hand lifts before traveling to the next object.
- The drawing hand and reveal mask must use the same path.
- The pen-tip anchor and new-ink front must remain within 4px by default.
- The first visible hand pixels must enter from the configured bottom edge or lower corner over 8–16 frames; an unapproved left- or top-edge entry fails QC.
- A visible forearm cutoff may not float entirely inside the canvas.
- The first 1.1 seconds of every scene must be sampled at 0.1-second intervals.
- Only one caption group may be visible at a time.
- The caption plate must disappear with its text.
- Final judgment must come from the delivered MP4, not an editor preview.

Detailed contracts:

- [Asset and approval workflow](references/workflow.md)
- [Semantic mapping and hand motion](references/measurement-and-motion.md)
- [Captions and internal QC](references/subtitles-and-qc.md)
- [Unified cover system](references/cover.md)

## Requirements

- Python 3 with Pillow (`python3 -m pip install pillow`) for hand-rig validation
- FFmpeg and FFprobe
- A renderer capable of addressable timelines and SVG mask animation
- An image generator or compositing tool for the final cover
- A MiniMax account only when narration generation is needed

HyperFrames and GSAP are supported when available, but an equivalent renderer may implement the same contract.

## Security

- Never commit MiniMax keys, tokens, or passwords to a project, skill, log, or GitHub repository.
- Read credentials only from environment variables or the system keychain.
- Do not automatically take over user accounts or publishing platforms.
- A local MP4 is a delivery artifact, not proof of publication.

## Repository layout

```text
handdraw-animation-skill/
├── SKILL.md
├── agents/openai.yaml
├── assets/
│   ├── cover-style-reference.png
│   ├── default-hand-c-side-grip.png
│   ├── default-hand-c-side-grip-rig.json
│   └── default-hand-c-side-grip-rig-card.png
├── references/
│   ├── workflow.md
│   ├── measurement-and-motion.md
│   ├── subtitles-and-qc.md
│   └── cover.md
└── scripts/
    ├── workflow_state.py
    ├── minimax_tts.py
    ├── validate_measurements.py
    ├── validate_hand_rig.py
    ├── validate_reveal_html.py
    ├── validate_caption_groups.py
    └── extract_boundary_sheets.py
```

`SKILL.md` is the execution entry point. `assets/` contains the reusable cover style reference and optional default hand rig. `references/` contains the detailed production contracts. `scripts/` provides approval state, narration, hand-rig, mapping, caption, and boundary-frame validation tools.

## License

Licensed under the [MIT License](LICENSE). Copyright (c) 2026 `xiongallen40-design`.
