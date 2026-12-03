<div align="center">

# xhs-science-digest

**An AI Agent Skill (`SKILL.md`) to summarize, scientifically fact-check, and archive Xiaohongshu (RedNote) popular-science videos and image-text notes into Obsidian Markdown · 小红书科普深度总结沉淀**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](./scripts/fetch_xhs.py)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-10B981)](./SKILL.md)
[![Obsidian](https://img.shields.io/badge/Obsidian-Compatible-7C3AED?logo=obsidian&logoColor=white)](#example-output)

<p>
  <strong>English</strong> · <a href="./README.zh-CN.md">简体中文</a>
</p>

</div>

---

## Why This Exists

Xiaohongshu (RedNote) is packed with concise popular-science videos and visual carousels, yet short-form content often drops sample sizes, dosage conditions, or citations—and sometimes disguises ads as science. **xhs-science-digest** extracts the media, reads slides and speech frame by frame, fact-checks key scientific claims online, and saves a crisp 6-module knowledge card to `~/Documents/XHS-Knowledge`.

![xhs-science-digest preview](./assets/preview.svg)

---

## Key Features & Workflow

- **Mobile Share Text & Local Media (`scripts/fetch_xhs.py`)**: Paste raw mobile share text (`xhslink.com`, `xhslink.cn`, `xiaohongshu.com`) or pass local videos/screenshots via `--file`.
- **Signed-in favorites**. Open saved videos and image-text notes directly from your profile after signing in with the browser. Specify a collection, note type, count, or request a list of links. [Favorites workflow](./references/favorites.md)
- **3-Tier Compliant Extraction**: Uses `yt-dlp` + `ffmpeg` (~6 min video chunks) first; falls back to user-authenticated browser reading (QR login by user in visible pane, **zero captcha bypass**) or local AirDropped `--file` media.
- **Multimodal Precision**: Captures spoken claims, visual charts/formulas with exact timestamps (`[02:14]`), or per-slide comparison tables/diagrams (`[P1]`, `[P2]`).
- **4-Level Scientific Verification**: Audits 2–4 core claims/citations/dosages via web search using `✅ 主流共识` (Consensus), `⚠️ 有前提条件` (Conditional), `❓ 存疑/学界争议` (Uncertain/Disputed), and `❌ 存在夸大或误导` (Misleading), plus sponsorship disclosure alerts.
- **Obsidian Vault Maintenance (`scripts/save_note.py`)**: Organizes notes under `~/Documents/XHS-Knowledge/<Domain>/`, rebuilds `INDEX.md`, and removes only `.tmp/<run_id>`.

```mermaid
flowchart LR
    A["Share Text / xhslink / Local --file"] --> B["1. fetch_xhs.py (yt-dlp + ffmpeg Split)"]
    G["Signed-in Favorites"] --> H["Open Saved Video or Image-text Note"]
    H --> B
    H --> C
    B --> C["2. Multimodal Read (Speech + Slides P1..Pn)"]
    C --> D["3. Scientific Fact-Check (4-Level Rating)"]
    D --> E["4. Build 6-Module Science Card"]
    E --> F["5. save_note.py -> INDEX.md & Clean .tmp"]
```

---

## Example Output

<details>
<summary>View sample 6-module XHS science card structure (synthesized example)</summary>

```markdown
---
title: "Caffeine Half-Life & Deep-Sleep Timing"
source_title: "<Original Xiaohongshu Note Title>"
author: "<Creator Handle>"
source_url: "https://www.xiaohongshu.com/explore/..."
note_type: "图文"
domain: "健康医学"
tags:
  - 科普
  - SleepScience
  - Caffeine
date_saved: "2026-11-29"
fact_check: "⚠️ 基本成立但有前提"
---

# Caffeine Half-Life & Deep-Sleep Timing

> **原帖信息**：博主 `<Creator Handle>` · 类型 `图文` · 来源 [原帖链接](https://www.xiaohongshu.com/explore/...) · 核查评级 **`⚠️ 基本成立但有前提`**

## 1. 核心结论与结构化框架
- Core rule of thumb + logic outline + numerical thresholds...

## 2. 通俗降维解释
- Accessible analogy explaining adenosine receptor blocking...

## 3. 底层原理深挖
- CYP1A2 genetic variance (3–7h half-life window) omitted by the short carousel...

## 4. 关键证据与溯源
- `[P2]` Chart showing slow-wave sleep delta-power drop under late afternoon dosing...

## 5. 事实核查与批判性审视
| 科学论断 | 评级 | 核查来源与条件限制 |
|---|---|---|
| "Stop caffeine 10 hours before bed" | ⚠️ 有前提条件 | Depends on dose & CYP1A2 fast/slow metabolizer phenotype |
| "Blocks adenosine receptors" | ✅ 主流共识 | Standard pharmacology consensus |

## 6. 可落地行动清单与避坑指南
- Practical cutoff schedule + tolerance/withdrawal caveats...
```

</details>

---

## Prerequisites

| Dependency | Required | Purpose |
|---|---|---|
| **Python 3** | Yes | Extraction & vault indexing scripts |
| **Agent browser tool** | For favorites | Read the collection in your signed-in browser session |
| **yt-dlp** | Recommended | Downloading Xiaohongshu video streams |
| **ffmpeg** | Recommended | Splitting long videos into ~6-minute segments (`--chunk-seconds 360`) |

---

## Quick Start

### 1. Install the Skill

```bash
git clone https://github.com/gleasonzheng-jpg/xhs-science-digest.git

# Symlink for Antigravity / Gemini CLI
ln -s "$(pwd)/xhs-science-digest" ~/.gemini/config/skills/xhs-science-digest

# Or copy to Claude Code / WorkBuddy
cp -R xhs-science-digest ~/.claude/skills/xhs-science-digest
```

### 2. Trigger via Your AI Agent

- `Summarize and fact-check this Xiaohongshu science post: <paste share text or URL>`
- `Organize these saved Xiaohongshu science slides into my knowledge base: /path/to/p1.png /path/to/p2.png`
- `Read the first 5 Xiaohongshu notes in my favorites. Include both videos and image-text notes.`
- `List the first 10 image-text notes in my Science collection with their links.`
- `Summarize, fact-check, and archive the first 3 videos in my favorites.`

If prompted, sign in through the visible browser and continue in the same session. The default is the first 5 matching notes in page order. Named collections are available when the site shows them.

### 3. Run Scripts Directly

```bash
# Extract media and metadata from share text or URL
python3 scripts/fetch_xhs.py --input "<share text or URL>"

# Process locally saved video or screenshots
python3 scripts/fetch_xhs.py --file "/path/to/video.mp4"

# Save science card, rebuild INDEX.md, and clean temp folder
python3 scripts/save_note.py \
  --topic "健康医学" \
  --title "Caffeine-Sleep-Science" \
  --content-file "/path/to/.tmp/run_id/note_draft.md" \
  --cleanup "/path/to/.tmp/run_id"
```

---

## Repository Structure

```text
xhs-science-digest/
├── SKILL.md                      # Main skill instructions (6-step workflow & fact-check rules)
├── assets/
│   └── preview.svg               # Architecture preview graphic
├── references/
│   ├── favorites.md              # Read and filter saved notes in a signed-in browser
│   └── note-template.md          # 6-module science card template & YAML frontmatter spec
├── scripts/
│   ├── fetch_xhs.py              # URL resolver, media extractor & ffmpeg splitter
│   ├── read_favorites.js         # Parse rendered note cards in the Favorites view
│   └── save_note.py              # Vault saver, INDEX.md rebuilder & safe temp cleanup
├── LICENSE
├── README.md
└── README.zh-CN.md
```

---

## Privacy & Compliance

- Optional `cookies.txt` stays locally at `~/.gemini/config/skills/xhs-science-digest/cookies.txt` (ignored by `.gitignore`).
- **Zero captcha bypass**: if Xiaohongshu requests sign-in, pause for normal QR scan or switch to local `--file` mode.

---

## Related Agent Skills

Explore the complete suite at [gleasonzheng-jpg](https://github.com/gleasonzheng-jpg):

| Skill | Focus | Links |
|---|---|---|
| **prompt-enhancer** | Intent-preserving prompt optimizer & deterministic validator | [Repo](https://github.com/gleasonzheng-jpg/prompt-enhancer) · [中文](https://github.com/gleasonzheng-jpg/prompt-enhancer/blob/main/README.zh-CN.md) |
| **wechat-video-digest** | WeChat articles & videos → fact-checked Obsidian notes | [Repo](https://github.com/gleasonzheng-jpg/wechat-video-digest) · [中文](https://github.com/gleasonzheng-jpg/wechat-video-digest/blob/main/README.zh-CN.md) |
| **xhs-science-digest** | Xiaohongshu science posts → verified Obsidian cards | [Repo](https://github.com/gleasonzheng-jpg/xhs-science-digest) · [中文](./README.zh-CN.md) |
| **chat-digest** | Cross-platform WeChat & QQ local daily chat digest | [Repo](https://github.com/gleasonzheng-jpg/chat-digest) · [中文](https://github.com/gleasonzheng-jpg/chat-digest/blob/main/README.zh-CN.md) |
| **todo-sync** | Actionable todo extractor, outbox contract & guarded QQ bot | [Repo](https://github.com/gleasonzheng-jpg/todo-sync) · [中文](https://github.com/gleasonzheng-jpg/todo-sync/blob/main/README.zh-CN.md) |

## License

[MIT](./LICENSE)
