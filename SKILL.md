---
name: xhs-science-digest
description: >-
  Read, summarize, fact-check, and archive Xiaohongshu (小红书) videos and
  image-text notes from share text, links, local media, or the user's signed-in
  Xiaohongshu favorites (收藏夹). Supports listing and filtering saved notes.
---

# 小红书科普内容深度总结与知识沉淀（xhs-science-digest）

将小红书**科普视频**与**纯图文科普笔记**转化为「通俗易懂 + 原理扎实 + 经联网核验 + 可落地行动」的高密度 Markdown 知识卡片，在对话中直接呈现。归档至 `~/Documents/XHS-Knowledge`（兼容 Obsidian）时更新总索引 `INDEX.md` 并清理临时下载媒体。

## 核心配置

- **知识库根目录**：`~/Documents/XHS-Knowledge`
- **总索引文件**：`~/Documents/XHS-Knowledge/INDEX.md`
- **临时工作目录**：`~/Documents/XHS-Knowledge/.tmp/<run_id>`（分析落盘后自动删除）
- **可选 Cookie 文件**：`~/.gemini/config/skills/xhs-science-digest/cookies.txt`（若存在会自动传入 `yt-dlp`）
- **笔记模板规范**：[note-template.md](./references/note-template.md)
- 下方脚本命令从 `SKILL.md` 所在目录运行。

## 从收藏夹读取笔记

用户要求读取自己的收藏时，先按[收藏夹读取流程](./references/favorites.md)进入用户本人登录后的「我 → 收藏」。按用户指定的收藏夹、类型和数量读取，类型可选视频、图文或两者。只需清单时返回标题、博主、类型和原帖链接。需要内容时直接从收藏卡片打开原帖，沿用下方的精读与核查流程。用户要求入库时再归档。

## 标准执行流程（6 步）

### 第 1 步：抓取与准备素材（三层阶梯兜底）

优先调用 [fetch_xhs.py](./scripts/fetch_xhs.py) 提取素材：

- **输入为小红书链接或手机端整段分享文案时**：
  ```bash
  python3 scripts/fetch_xhs.py \
    --input "<用户发来的原文或链接>"
  ```
- **输入为本地视频或图片文件时**（支持传入多个 `--file`）：
  ```bash
  python3 scripts/fetch_xhs.py \
    --file "/path/to/video_or_img1" [--file "/path/to/img2"]
  ```

根据脚本输出的 JSON `status` 分流处理：
1. **`status == "ok"`**：直接使用返回的 `media_files` 与 `metadata` 进入第 2 步。
2. **`status == "need_browser_for_imagetext"` 或 `status == "need_browser_or_local"`**：
   - 使用当前 Agent 可用的浏览器打开 `resolved_url`（或 `source_url`）。来自收藏的笔记优先在原登录会话中点击对应收藏卡片。
   - 若小红书页面弹出登录提示，请用户在可见浏览器中完成扫码或网页登录，登录后继续使用同一会话。遇到平台验证时暂停，由用户通过网页的正常流程处理。
   - 在浏览器中提取完整标题、博主昵称、正文文案、标签，以及所有图文图片（可保存截图或下载图集到 `.tmp` 目录）或视频信息。
3. **若网页访问仍受限或被拦截**：
   - 直接如实告知用户当前链接受平台访问限制，请用户在手机小红书「保存视频」或截取图文页后，隔空投送（AirDrop）到 Mac，把本地文件路径发回对话，再用 `--file` 模式无缝接续。

### 第 2 步：多模态精读（画面 + 语音 + 正文）

- 使用当前 Agent 的多模态工具读取 `media_files` 中的视频或图片，或直接阅读已在浏览器中打开的素材。长视频可能由脚本用 `ffmpeg` 按约 6 分钟切段。
- **视频笔记重点捕捉**：口播核心论点、画面中的图表/公式/实验演示/文字字幕、关键论据对应的**时间戳**（多段视频时按 `start_sec` 换算回原视频绝对时间）。
- **图文笔记重点捕捉**：逐页读取每张图片里的文字、对比表、流程图（记录对应页码如 `P2`、`P5`），并结合原帖正文文案与作者补充说明。

### 第 3 步：联网事实核查与批判性审视

- 针对科普内容中**最关键的 2～4 个科学论断、统计数字、因果声称、论文引用或反常识建议**，使用 `search_web` 查证权威来源（学术综述、权威医疗/科普机构、教科书共识等）。
- 明确区分：
  - `✅ 主流共识`：有充分科学依据与权威共识支持
  - `⚠️ 有前提条件`：基本成立，但原帖省略了适用人群、剂量、实验条件或边界限制
  - `❓ 存疑/学界争议`：目前证据有限、样本过小或尚无定论
  - `❌ 存在夸大或误导`：与现有可靠证据矛盾、偷换概念或明显标题党
- 若原帖存在商业软广、利益相关倾向或过度简化，客观标注提醒。

### 第 4 步：按 6 模块模板撰写深度笔记

开始撰写前先阅读 [note-template.md](./references/note-template.md)，严格落实全部 6 大固定模块与 YAML frontmatter 字段：
1. 核心结论与结构化框架（一句话结论 + 逻辑脉络 + 关键概念/数据）
2. 通俗降维解释（少术语、多类比，外行秒懂）
3. 底层原理深挖（补齐视频/图文略过的因果机制与科学背景）
4. 关键证据与溯源（关键图表结论、时间戳/图页号、论文或出处线索）
5. 事实核查与批判性审视（逐条评级 + 权威参考链接 + 原帖盲区）
6. 可落地行动清单与避坑指南（具体可执行做法 + 避坑提醒）

**写作约束**：高信息密度、层次清爽、绝不凑字数；没有提及的论文/数据绝不编造。

### 第 5 步：自动归档、更新总索引与清理临时文件

将写好的完整 Markdown 内容先写入 `workdir/note_draft.md`（若无 `workdir` 可通过 `--stdin`），再运行 [save_note.py](./scripts/save_note.py)：

```bash
python3 scripts/save_note.py \
  --topic "<一级主题目录，如：健康医学>" \
  --title "<简洁清晰的笔记标题>" \
  --content-file "<workdir>/note_draft.md" \
  --cleanup "<workdir>"
```

验证输出 JSON 中：
- `saved_path` 已成功生成；
- `index_path`（`INDEX.md`）已刷新；
- `cleaned_workdir` 为 `true`（仅清理 `~/Documents/XHS-Knowledge/.tmp/` 下的临时下载文件，**绝不删除**用户自行传入的本地文件）。

### 第 6 步：对话直接呈现与文件链接

单篇在对话中直接展示完整的 6 模块科普知识笔记，并给出 Markdown 笔记和 `INDEX.md` 的本地文件链接。收藏批量处理时逐条给出阅读结论、可用的归档链接和读取失败的原因。
