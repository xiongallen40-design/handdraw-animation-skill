[English](README.md) | **简体中文**

# Handdraw Animation Skill

把用户提供的口播稿、逐幕母图、人物/动物/物体参考图、配音或现有工程，制作成带真实持笔手、语义测绘、字幕、配音和统一发布封面的手绘解释动画。

这不是全自动视频生成器。工作流在两个关键节点强制停止，让用户先判断内容和画面，再决定是否继续投入制作。

## 它解决什么问题

普通的“手绘动画”经常只是几张完整图片依次淡入，或者让一只手在画面上机械移动，远处的图像却自行出现。

本 Skill 使用另一套约束：

- 每幕从空白纸面开始。
- 完整母图始终保持静止，动画只推进语义遮罩。
- 墨迹只在笔尖经过的位置出现。
- 持笔手与显影遮罩共用同一条路径和时间进度。
- 双锚点手部 rig 同时约束笔尖和画外人体来源。右手默认从底部或右下进入，左手镜像处理。
- 入场和退场由 `forearm_exit_anchor + entry_edge` 求解，不再使用从左侧平移的固定偏移；30fps 下用 8–16 帧完成首次接触。
- 已经画出的内容持续保留，不会先出现、变白、再刷回来。
- 每个绘制区块对应当时的口播内容。
- 用户没有批准关键节点时，工作流不能继续。

## 和火柴人动画 Skill 的区别

`handdraw-animation` 与 `stickman-animation` 是两个独立 Skill。

| Skill | 默认画面 | 适用场景 |
|---|---|---|
| `handdraw-animation` | 精致的逐幕手绘母图，支持人物、动物、物体、卡通形象、信息图和复杂场景 | 需要较高审美、逐幕构图和真实手绘测绘的视频 |
| `stickman-animation` | 默认小黑人或用户指定的简化主体 | 结构更简单的火柴人解释动画 |

手绘动画 Skill 不会调用默认小黑人，也不会修改火柴人动画工程。

## 工作流程

```text
盘点用户资源
    ↓
分段与逐幕口播稿
    ↓
生成或整理全部逐幕母图
    ↓
[审批门 A] 用户审核口播稿 + 全部母图
    ↓ 批准后
正式配音 + 逐字时间 + 语义测绘
    ↓
制作约 15 秒真实样片
    ↓
[审批门 B] 用户审核动作、审美、配音和字幕
    ↓ 批准后
扩展全部场景
    ↓
拼片、字幕、渲染与内部质检
    ↓
生成并校验同画风平台封面
    ↓
完整视频 + 封面
```

### 审批门 A：逐幕口播稿与母图

完成全部逐幕口播稿和母图后，Agent 必须停止并展示：

- 完整逐幕口播稿。
- 每幕母图。
- 语义对象与口播关键词的对应关系。
- 全部母图接触表或逐张预览。
- 包含笔尖锚点、前臂出口锚点、方向箭头和中心/四角预览的手部 rig 检查卡。

用户明确批准后，才能生成正式配音、语义测绘和 15 秒样片。

### 审批门 B：15 秒样片

样片必须使用正式母图、正式配音、真实逐字时间、正式字幕、真实持笔手和最终测绘方式，不能使用简化占位动画。

用户需要审核：

- 笔尖是否贴着新增墨迹。
- 手是否具有抖动、停顿、回描、提笔和换位。
- 前臂是否持续连接配置的底边或下角，而不是完整悬浮在画面内部。
- 每个对象是否对应当前口播。
- 新幕是否从空白纸开始。
- 母图审美、配音和字幕是否合格。

用户明确批准后，Agent 才能批量制作完整视频。

### 最终封面

最终 MP4 通过内部质检后，Skill 会为主发布平台输出一张封面。固定识别系统是暖象牙纸、钢笔线稿、一个克制强调色、强标题和充足留白；标题与主题插画必须来自当前视频。仓库中的参考图只用于锁定质感和层级，不能把其中的具体文字和物件机械复用到新视频。

未指定平台时默认制作 3:4 抖音封面；以 B 站为主时默认使用 16:9。文字、比例、缩略图可读性和最终文件路径未验证前，工作流不能标记为完成。

## 支持的用户资源

Skill 会先盘点已有资源，缺什么才生成什么。

| 用户已有资源 | Skill 的处理方式 |
|---|---|
| 只有文章或主题 | 改写口播、分幕并生成母图 |
| 已有完整口播稿 | 保留观点，只做必要的分幕和口播流畅度处理 |
| 已有部分母图 | 沿用合格图片，只补缺失场景 |
| 已有全部母图 | 先检查一致性和可测绘性，不擅自重画 |
| 已有主体参考图 | 保留核心识别特征并用于所有场景 |
| 已有配音 | 优先复用，并提取或读取逐字时间 |
| 已有参考视频 | 拆解其动作规律，不直接复制无关素材 |
| 已有视频工程 | 恢复当前阶段，只做必要修改 |

当前任务上传或明确指定的资源优先。Skill 不会擅自从其他旧项目借用人物、母图、配音或持笔手。

当当前请求和项目都没有可用持笔手时，仓库提供一个可选的 C 型低位侧握马克笔。使用时把资产和 rig 复制到项目，保持仓库原件不变，并把 rig 检查卡放入审批门 A；用户选择的其他手型始终优先。

## 安装

### 多端共用一份真源（推荐）

先克隆到通用 Skills 目录：

```bash
mkdir -p ~/.agents/skills ~/.codex/skills ~/.claude/skills ~/.hermes/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.agents/skills/handdraw-animation
```

再为不同宿主建立入口：

```bash
ln -s ~/.agents/skills/handdraw-animation ~/.codex/skills/handdraw-animation
ln -s ~/.agents/skills/handdraw-animation ~/.claude/skills/handdraw-animation
ln -s ~/.agents/skills/handdraw-animation ~/.hermes/skills/handdraw-animation
```

如果目标位置已经存在同名文件或目录，不要直接覆盖；先确认旧版本是否需要保留。

### 只安装到单个宿主

Codex：

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.codex/skills/handdraw-animation
```

Claude Code：

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.claude/skills/handdraw-animation
```

Hermes：

```bash
mkdir -p ~/.hermes/skills
git clone https://github.com/xiongallen40-design/handdraw-animation-skill.git \
  ~/.hermes/skills/handdraw-animation
```

## 使用方式

可以直接提供资源并说明目标：

```text
使用 handdraw-animation，把这篇口播稿制作成横版手绘动画。
我已经上传了主体参考图，请先完成逐幕口播稿和母图，等我确认后再做样片。
```

```text
使用 handdraw-animation。口播稿和前四幕母图已经完成，沿用这些资源并补齐后面的母图。
不要直接做完整视频，先提交全部口播和母图给我审核。
```

```text
使用 handdraw-animation，继续这个现有工程。先读取 .handdraw-workflow.json，告诉我现在停在哪个审批门。
```

在 Codex 中也可以显式写成：

```text
使用 $handdraw-animation，根据我上传的母图和口播稿制作视频。
```

## 审批状态

Skill 使用项目根目录的 `.handdraw-workflow.json` 保存状态。

常见状态：

- `awaiting-script-masters-approval`：等待用户审核口播稿和母图。
- `ready-for-sample`：可以制作 15 秒样片。
- `awaiting-sample-approval`：等待用户审核样片。
- `ready-for-full-video`：可以制作完整视频。
- `complete`：完整视频、内部质检与平台封面均已完成。

即使切换 Codex、Claude Code、Hermes 或重新开始会话，也可以根据状态文件恢复流程。

## 动画质量约束

- 画面可以比对应关键词提前 0–350ms，不能明显落后。
- 路径加入约 2–3px 的轻微抖动。
- 起笔、收笔稍慢，中段存在自然停顿。
- 换对象时先提笔，再移动到下一笔起点。
- 手和遮罩必须共用同一条路径。
- 笔尖锚点到新增墨迹前沿默认不超过 4px。
- 第一批手部像素必须在 8–16 帧内从配置的底边或下角进入；未经批准从左边或上边进入直接判退。
- 可见的前臂截口不得完整悬浮在画布内部。
- 每幕首帧和前 1.1 秒需要连续抽帧检查。
- 字幕同一时刻只能显示一组。
- 字幕底板必须随文字一起消失。
- 最终判断必须来自交付 MP4，而不是工程预览截图。

详细规则：

- [资源与审批流程](references/workflow.md)
- [测绘与手部运动](references/measurement-and-motion.md)
- [字幕与内部质检](references/subtitles-and-qc.md)
- [统一手绘封面](references/cover.md)

## 依赖

- Python 3；手部 rig 校验需要 Pillow（`python3 -m pip install pillow`）
- FFmpeg / FFprobe
- 可生成可寻址时间线和 SVG 遮罩动画的视频工具
- 可生成或排版最终封面的图像工具
- MiniMax 账号仅在需要生成配音时使用

如果宿主支持 HyperFrames，可以使用 HyperFrames 和 GSAP 实现测绘与拼片；也可以使用具备等价能力的其他渲染器。

## 安全

- MiniMax key、token 和密码不得写入项目、Skill、日志或 GitHub。
- 凭证只从环境变量或系统钥匙串读取。
- 不自动接管用户账户或发布平台。
- 本地生成 MP4 不等于已经发布；真实发布需要平台链接或数据证明。

## 仓库结构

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

`SKILL.md` 是执行入口；`assets/` 保存可复用的封面风格参考和可选默认手部 rig；`references/` 保存详细制作契约；`scripts/` 提供审批状态、配音、手部 rig、测绘、字幕和边界抽帧验证工具。

## License

本项目采用 [MIT License](LICENSE)，版权归 `xiongallen40-design` 所有。
