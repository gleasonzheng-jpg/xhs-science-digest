<div align="center">

# xhs-science-digest

**面向 AI Agent 的小红书科普深度总结与知识沉淀 Skill（`SKILL.md`）：多模态精读、科学论断联网核查与 Obsidian 知识卡片归档**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](./scripts/fetch_xhs.py)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-10B981)](./SKILL.md)
[![Obsidian](https://img.shields.io/badge/Obsidian-兼容库-7C3AED?logo=obsidian&logoColor=white)](#效果样例)

<p>
  <a href="./README.md">English</a> · <strong>简体中文</strong>
</p>

</div>

---

## 为什么需要它

小红书上有大量高赞科普视频与图集，但短视频与卡片天然受篇幅限制，常省略实验样本量、适用人群、剂量前提或文献出处，甚至将软广包装成科普。**xhs-science-digest** 自动拉取并切分视频或图文，逐帧/逐页精读后联网核查关键科学论断，并沉淀为结构化的 6 模块知识卡片保存到 `~/Documents/XHS-Knowledge`。

![xhs-science-digest 架构预览](./assets/preview.svg)

---

## 核心特性与流程

- **多形态输入（[fetch_xhs.py](./scripts/fetch_xhs.py)）**：支持直接粘贴手机端分享整段文案、短链/长链（`xhslink.com`、`xhslink.cn`、`xiaohongshu.com`），或传入本地科普视频与图文截图（`--file`）。
- **收藏夹读取**。用户在浏览器登录小红书后，Skill 从「我 → 收藏」直接打开原帖，按指定的收藏夹、类型和数量读取视频与图文。也可以只列清单。[使用说明](./references/favorites.md)
- **三层阶梯合规抓取**：优先 `yt-dlp` + `ffmpeg`（长视频自动按约 6 分钟切段）；需登录时交由用户扫码，**严禁绕过验证码或反爬**；网页受限时无缝改走本地 `--file` 模式。
- **多模态逐页精读**：视频记录口播论点、公式演示与绝对时间戳（如 `[02:14]`）；图文逐页提取对比表与流程图（标注 `P1`、`P2`）。
- **4 级科学事实核查**：针对关键科学结论、统计数字与反常识建议进行联网查证，标注 `✅ 主流共识` / `⚠️ 有前提条件` / `❓ 存疑/学界争议` / `❌ 存在夸大或误导`，并提示软广或过度简化盲区。
- **Obsidian 知识库自动维护（[save_note.py](./scripts/save_note.py)）**：按领域归档至 `~/Documents/XHS-Knowledge/<主题>/`，刷新总索引 `INDEX.md`，仅清理 `.tmp/<run_id>` 临时文件。

```mermaid
flowchart LR
    A["分享文案 / xhslink / 本地 --file"] --> B["1. fetch_xhs.py (yt-dlp + ffmpeg 切段)"]
    G["已登录的收藏夹"] --> H["浏览器打开视频 / 图文原帖"]
    H --> B
    H --> C
    B --> C["2. 多模态精读 (口播 + 图文 P1..Pn)"]
    C --> D["3. 联网科学核查 (4 级评级)"]
    D --> E["4. 生成 6 模块科普知识卡片"]
    E --> F["5. save_note.py -> 更新 INDEX.md 并清理 .tmp"]
```

---

## 效果样例

<details>
<summary>查看生成的 6 模块小红书科普卡片结构示例（脱敏合成样例）</summary>

```markdown
---
title: "咖啡因半衰期与深度睡眠时间窗"
source_title: "<小红书原帖标题>"
author: "<博主昵称>"
source_url: "https://www.xiaohongshu.com/explore/..."
note_type: "图文"
domain: "健康医学"
tags:
  - 科普
  - 睡眠科学
  - 咖啡因
date_saved: "2026-11-29"
fact_check: "⚠️ 基本成立但有前提"
---

# 咖啡因半衰期与深度睡眠时间窗

> **原帖信息**：博主 `<博主昵称>` · 类型 `图文` · 来源 [原帖链接](https://www.xiaohongshu.com/explore/...) · 核查评级 **`⚠️ 基本成立但有前提`**

## 1. 核心结论与结构化框架
- 一句话核心结论 + 逻辑脉络 + 关键生理参数...

## 2. 通俗降维解释
- 用浅显类比讲清腺苷受体竞争性拮抗机制...

## 3. 底层原理深挖
- 补齐原图集略过的 CYP1A2 代谢酶基因差异（半衰期 3～7 小时波动）...

## 4. 关键证据与溯源
- `[P2]` 图表中下午晚些时候摄入咖啡因对慢波睡眠 δ 波功率的影响...

## 5. 事实核查与批判性审视
| 科学论断 | 评级 | 核查依据与适用边界 |
|---|---|---|
| “睡前 10 小时必须停喝咖啡” | ⚠️ 有前提条件 | 取决于摄入剂量及个体属于 CYP1A2 快/慢代谢型 |
| “咖啡因通过竞争腺苷受体抑制困意” | ✅ 主流共识 | 药理学教科书与主流文献一致支持 |

## 6. 可落地行动清单与避坑指南
- 按个人入睡时间倒推截止点 + 耐受性与戒断反应提醒...
```

</details>

---

## 环境依赖

| 依赖 | 是否必需 | 说明 |
|---|---|---|
| **Python 3** | 必需 | 素材提取与知识库归档脚本 |
| **Agent 浏览器工具** | 收藏夹读取需要 | 使用用户在可见浏览器中登录后的会话 |
| **yt-dlp** | 推荐安装 | 用于提取小红书视频流 |
| **ffmpeg** | 推荐安装 | 用于长视频自动按约 6 分钟切段（`--chunk-seconds 360`） |

---

## 快速开始

### 1. 安装到 Agent Skills 目录

```bash
git clone https://github.com/gleasonzheng-jpg/xhs-science-digest.git

# 软链到 Antigravity / Gemini 配置目录
ln -s "$(pwd)/xhs-science-digest" ~/.gemini/config/skills/xhs-science-digest

# 或复制到 Claude Code / WorkBuddy
cp -R xhs-science-digest ~/.claude/skills/xhs-science-digest
```

### 2. 在对话中直接触发

- `帮我总结并核查这条小红书科普：<粘贴小红书分享文案或链接>`
- `把这几张小红书科普图文整理入库：/path/to/p1.png /path/to/p2.png`
- `读取我小红书收藏里前 5 篇笔记，视频和图文都可以，先给我每篇的要点。`
- `只列出「科普」收藏夹里前 10 条图文的标题和链接。`
- `把我收藏的前 3 条视频做成科普笔记并归档。`

需要登录时，在 Skill 打开的可见浏览器中完成扫码或网页登录即可。同一会话继续读取，默认取页面中前 5 篇符合条件的笔记。指定分组时，以网页版实际显示的收藏夹为准。

### 3. 单独运行脚本

```bash
# 提取小红书链接或分享文案中的素材
python3 scripts/fetch_xhs.py --input "<小红书分享文案或链接>"

# 处理本地保存的视频或图片
python3 scripts/fetch_xhs.py --file "/path/to/video.mp4"

# 保存知识卡片并更新 INDEX.md
python3 scripts/save_note.py \
  --topic "健康医学" \
  --title "咖啡因与深度睡眠" \
  --content-file "/path/to/.tmp/run_id/note_draft.md" \
  --cleanup "/path/to/.tmp/run_id"
```

---

## 目录结构

```text
xhs-science-digest/
├── SKILL.md                      # Skill 主指令（6 步流程、事实核查与合规边界）
├── assets/
│   └── preview.svg               # 架构预览图
├── references/
│   ├── favorites.md              # 登录后读取、筛选收藏笔记
│   └── note-template.md          # 6 模块科普知识卡片模板与 YAML frontmatter 规范
├── scripts/
│   ├── fetch_xhs.py              # 链接解析、视频/图文提取与 ffmpeg 自动分段
│   ├── read_favorites.js         # 读取收藏页面上已渲染的笔记卡片
│   └── save_note.py              # 卡片落盘、INDEX.md 重建与临时目录清理
├── LICENSE
├── README.md
└── README.zh-CN.md
```

---

## 隐私与合规边界

- 可选 `cookies.txt` 保存在本地 `~/.gemini/config/skills/xhs-science-digest/cookies.txt`（已列入 `.gitignore`）。
- 遇到登录或验证提示时绝不绕过，由用户在可见窗格扫码或切换本地 `--file` 模式处理。

---

## 系列 Skill 导航

完整合集见 [gleasonzheng-jpg](https://github.com/gleasonzheng-jpg)：

| Skill | 核心功能 | 传送门 |
|---|---|---|
| **prompt-enhancer** | 结构化提示词增强器与确定性自检 | [仓库](https://github.com/gleasonzheng-jpg/prompt-enhancer/blob/main/README.zh-CN.md) · [English](https://github.com/gleasonzheng-jpg/prompt-enhancer) |
| **wechat-video-digest** | 微信公众号视频与长文深度总结沉淀（Obsidian） | [仓库](https://github.com/gleasonzheng-jpg/wechat-video-digest/blob/main/README.zh-CN.md) · [English](https://github.com/gleasonzheng-jpg/wechat-video-digest) |
| **xhs-science-digest** | 小红书科普视频与图文深度核查沉淀（Obsidian） | [仓库](./README.zh-CN.md) · [English](./README.md) |
| **chat-digest** | 微信 / QQ 跨平台本地聊天日报与信号提取 | [仓库](https://github.com/gleasonzheng-jpg/chat-digest/blob/main/README.zh-CN.md) · [English](https://github.com/gleasonzheng-jpg/chat-digest) |
| **todo-sync** | 聊天待办自动抽取去重、标准 outbox 与 QQ 官方机器人 | [仓库](https://github.com/gleasonzheng-jpg/todo-sync/blob/main/README.zh-CN.md) · [English](https://github.com/gleasonzheng-jpg/todo-sync) |

## License

[MIT](./LICENSE)
