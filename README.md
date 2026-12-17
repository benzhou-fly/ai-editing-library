# AI 剪辑库 / AI Editing Library

[简体中文](#简体中文) · [English](#english)

## 简体中文

**灰哥口播精剪 SOP** 是一套 Codex 剪辑技能，适用于软件教程、AI 工具演示和产品操作口播。它把素材盘点、镜头规划、实操聚焦、字幕音效和成片核验串成一套可复用的流程，默认交付可编辑时间线。

[2026.12.17.3 变更日志](skills/tutorial-talking-head-edit/CHANGELOG.md) · [组件索引](skills/tutorial-talking-head-edit/components/README.md#组件索引) · [交付门禁](skills/tutorial-talking-head-edit/references/checklist.md#交付门禁)

- 新片首剪默认将人物画面与对应人声同步调至 **1.15×**，再定位画面、字幕和音效。局部续剪沿用现有配速。
- 画风可选 **亮色奶油底** 或 **暗色**。两套预设各自包含配色、卡片、素材、动效节奏、运镜、字幕与人物小窗、音效。省略画风时，按项目定风格，并通过样段确认。续剪默认沿用已确认的风格。[查看预设参数](skills/tutorial-talking-head-edit/references/motion-audio.md#画面风格预设)
- 实操使用真实录屏或截图。先验证代表样段，再把通过的标题、图标、动画和声音参数用到全片。
- 对照口播检查「初态 → 动作 → 结果」，按最终播放速度核对画面可读性、声画同步与素材关联。需要导出时，进一步核验实际视频文件。

实际时间线编辑与导出依赖已连接的 ChatCut。联动时可用 OpenMotion 制作动态图形片段。FFmpeg 和 FFprobe 可用于本地诊断。配音与口型同步走独立工作流。

### 安装与调用

下载仓库 ZIP 并解压，或克隆仓库。将 [`skills/tutorial-talking-head-edit`](skills/tutorial-talking-head-edit) 整个目录复制到 Codex 技能目录，通常为 `~/.codex/skills/`。如果设置了 `CODEX_HOME`，则复制到 `$CODEX_HOME/skills/`。保留 `SKILL.md`、`CHANGELOG.md`、`agents/`、`components/`、`references/` 和 `scripts/`，打开新会话后即可调用。

> 使用 $tutorial-talking-head-edit 剪辑这条口播教程，画风用亮色奶油底。人物视频和实操录屏在同一个项目文件夹里。先验证样段，再完成全片。

[阅读中文使用说明](skills/tutorial-talking-head-edit/references/使用说明.md)

## English

**GrayGe’s Talking-Head Editing SOP** is a Codex skill for software tutorials, AI tool walkthroughs, and product demos with a presenter. It guides media review, shot planning, screen-recording close-ups, captions, sound effects, and final quality checks. The default deliverable is an editable timeline.

[2026.12.17.3 changelog](skills/tutorial-talking-head-edit/CHANGELOG.md) · [Component index](skills/tutorial-talking-head-edit/components/README.md#组件索引) · [Delivery checks](skills/tutorial-talking-head-edit/references/checklist.md#交付门禁)

- For a new edit, set the presenter video and voice track to **1.15×** by default. Then time visuals, captions, and sound effects to the retimed timeline. Keep the existing speed for local revisions.
- Choose **Light Cream** or **Dark**. Each preset defines colors, cards, assets, animation timing, camera moves, captions, the presenter inset, and sound effects. Leave the style open to choose settings for the project and validate them on a sample segment. Revisions retain the established style by default. [View preset settings in Chinese](skills/tutorial-talking-head-edit/references/motion-audio.md#画面风格预设)
- Use authentic screen recordings or screenshots for software demonstrations. Validate a representative sample before applying title, icon, motion, and audio settings across the edit.
- Match the starting state, action, and visible result to the narration. Check readability, A/V sync, and asset links at final playback speed. When exporting, verify the rendered file.

Timeline editing and exports require a connected ChatCut session. OpenMotion can produce motion graphics for placement in ChatCut. FFmpeg and FFprobe are optional for local file diagnostics. Voice generation and lip syncing are handled separately.

### Installation and use

Download and extract the repository ZIP, or clone the repository. Copy the entire [`skills/tutorial-talking-head-edit`](skills/tutorial-talking-head-edit) directory into the Codex skills directory, usually `~/.codex/skills/`. If you set `CODEX_HOME`, use `$CODEX_HOME/skills/`. Keep `SKILL.md`, `CHANGELOG.md`, `agents/`, `components/`, `references/`, and `scripts/` together, then start a new session.

> Use $tutorial-talking-head-edit to edit this talking-head tutorial with the Light Cream preset. The presenter footage and screen recordings are in the same project folder. Validate a sample segment before completing the edit.

The skill instructions and reference documents are written in Chinese.
