# xhs-science-digest

一个面向 AI Agent 的**小红书科普内容深度总结与知识沉淀 Skill**：将小红书科普视频与纯图文科普笔记转化为「通俗易懂 + 原理扎实 + 经联网核验 + 可落地行动」的 6 模块 Markdown 知识卡片，自动归档至 `~/Documents/XHS-Knowledge`（兼容 Obsidian），同步更新总目录 `INDEX.md` 并自动清理临时下载媒体。

## 核心特性

- **多输入形态**：支持直接粘贴小红书手机端整段分享文案、短链/长链（`xhslink.com`、`xhslink.cn`、`xiaohongshu.com`），以及本地保存的科普视频或图文截图（`--file`）。
- **三层阶梯抓取（合规兜底）**：
  1. `scripts/fetch_xhs.py` 优先提取视频、图集与元数据，长视频自动用 `ffmpeg` 按约 6 分钟切段。
  2. 需登录浏览的图文/页面由浏览器子 Agent 协助，在可见窗格交由用户扫码登录，**绝不绕过验证码或反爬校验**。
  3. 网页受限时无缝切换本地 `--file` 模式（例如手机保存后 AirDrop 至 Mac）。
- **多模态精读**：视频捕捉口播论点、图表/公式/字幕与绝对时间戳；图文逐页提取对比表、流程图（标注 `P1`、`P2`）并结合原帖文案。
- **科学论断联网核查**：针对关键科学结论、统计数字、论文引用与反常识建议进行联网查证，标注 4 级评级（`✅ 主流共识` / `⚠️ 有前提条件` / `❓ 存疑/学界争议` / `❌ 存在夸大或误导`），并客观提醒软广或简化盲区。
- **Obsidian 兼容知识库**：自动按主题目录归档并维护 `INDEX.md`，落盘后自动清理 `.tmp/` 临时媒体（绝不删用户原文件）。

## 目录结构

```text
xhs-science-digest/
├── SKILL.md                      # Skill 主指令（6 步标准执行流程、事实核查与输出契约）
├── references/
│   └── note-template.md          # 6 模块科普知识卡片模板与 YAML frontmatter 规范
├── scripts/
│   ├── fetch_xhs.py              # 小红书链接解析、视频/图文素材提取与长视频切段
│   └── save_note.py              # Markdown 知识卡片落盘、INDEX.md 重建与临时文件清理
├── LICENSE
└── README.md
```

## 环境依赖

- **Python 3**
- **yt-dlp**（用于拉取小红书视频流）
- **ffmpeg**（用于长视频自动切段与媒体处理）

## 安装方式

将本仓库克隆或软链到你的 Agent Skills 目录中即可：

```bash
git clone https://github.com/gleasonzheng-jpg/xhs-science-digest.git

# 例如安装到 Antigravity / Gemini 配置目录
ln -s "$(pwd)/xhs-science-digest" ~/.gemini/config/skills/xhs-science-digest

# 或复制到 Claude Code / WorkBuddy 等支持 SKILL.md 规范的 skills 目录
cp -R xhs-science-digest ~/.claude/skills/xhs-science-digest
```

## 使用示例

安装后，直接向 Agent 发送小红书分享文案、链接或本地视频/截图路径即可触发：

- `帮我总结并核查这条小红书科普：<粘贴小红书分享文案或链接>`
- `把这几张小红书科普图文整理入库：/path/to/p1.png /path/to/p2.png`

也可以单独运行脚本进行素材准备与归档：

```bash
# 提取小红书链接或分享文案中的素材
python3 scripts/fetch_xhs.py --input "<小红书分享文案或链接>"

# 处理本地视频或图片
python3 scripts/fetch_xhs.py --file "/path/to/video.mp4"

# 保存知识卡片并更新 INDEX.md
python3 scripts/save_note.py \
  --topic "健康医学" \
  --title "笔记标题" \
  --content-file "/path/to/note_draft.md" \
  --cleanup "/path/to/.tmp/run_id"
```

## 隐私与合规说明

- 可选 Cookie 文件默认位于 `~/.gemini/config/skills/xhs-science-digest/cookies.txt`（已加入 `.gitignore`，切勿上传至公开仓库）。
- 仅用于个人科普知识整理，遇登录或验证限制时请通过正规登录或本地保存文件处理。

## License

[MIT](./LICENSE)
