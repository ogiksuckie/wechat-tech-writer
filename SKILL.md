---
name: wechat-tech-writer
description: >-
  将原始素材、操作笔记、脚本/配置经验或截图整理为高打开率、去 AI 味的微信公众号技术贴，并直接输出
  兼容微信编辑器的单文件 HTML（集成了预览、备选标题/摘要复制、配图 Prompt 管理与一键「复制到公众号」功能，
  直接保存至当前工作区）。当用户说“写一篇公众号技术贴”“把这些素材整理成公众号文章”“帮我排版发公众号”
  “生成一篇微信技术文章”，或提供操作记录、提示词、代码/工具配置素材准备发公众号时使用。
  Turn raw notes, tool configs, code/workflow experiments, or screenshots into crisp,
  anti-AI-slop WeChat Official Account technical articles and output a self-contained,
  directly copyable HTML file inside the current workspace.
---

# WeChat Tech Writer (`wechat-tech-writer`)

将零散技术素材直接加工为**适合手机阅读、去 AI 味、兼容微信公众平台编辑器**的图文 HTML，并保存为当前工作区下**双击即可预览、点击即可直接复制**的单文件交付物（彻底替代“粘贴到中间文件 → 打开复制工具 → 手动归档”的繁琐流程）。

> **工作区原则**：所有成品文件保存在**当前工作区**（默认 `./articles/YYYY-MM-DD_<slug>.html`，若用户指定路径或当前工作区已有对应文章目录则顺应之），不绑定个人私有绝对路径。

---

## 工作流程

### 第一步：读取素材与探查工作区历史

1. **完整读取素材**：
   - 读取用户给出的文字、代码、配置、草稿文件或链接；**如果素材中包含截图或图片，必须逐张查看**。
   - 提取真实技术细节、前后对比状态、容易踩的坑（严禁编造素材中没有的收益数字）。
2. **扫描当前工作区历史文章**（避开近期已用开场与配色）：
   - 查看当前工作区是否存在 `./articles/`（或用户指定的输出目录），运行：
     ```bash
     python3 "<skill_dir>/scripts/build_wechat_article.py" --scan-history ./articles
     ```
   - 记下最近 2–3 篇使用过的**开场类型**和**主色方案**，本篇主动错开。

---

### 第二步：快速对齐（能不问就不问）

- 如果用户已经给出完整素材和明确倾向，**跳过提问，直接进入撰写**。
- 仅当素材存在多个同等重要的切入点、或看不清目标读者深浅时，用**一条短消息**问 1–2 个关键问题，每题给 2–3 个选项并标出**默认推荐**。

---

### 第三步：撰写内容与编写纯净 HTML 片段

动笔前读取两份规范（按需加载，不偏离规范）：
- 写作结构、标题公式、开场库与去 AI 味红线：[references/writing-guide.md](./references/writing-guide.md)
- 微信编辑器 HTML 兼容红线、语义色板与绘图 Prompt 规范：[references/wechat-html-spec.md](./references/wechat-html-spec.md)

执行要点：
1. **定单爆点**：只抓一个反差点，不贪多；按题材从「单点小技巧 / 多方法对比 / 系统配置与避坑 / 提示词与模板」中选最自然的一类骨架。
2. **拟标题与摘要**：
   - 输出 **3 个不同公式的备选标题**（禁用“一文搞懂”“保姆级”“提升N倍”等 AI 套话），标出 1 个推荐款及一行理由。
   - 写 1 句 **50 字以内的分享摘要**（补全适用人群与获得感，不重复标题）。
3. **写正文 `<section>` 片段**：
   - 严格使用内联 `style` 与 `<section>` / `<p>` / `<span>` / `<code>` / `<table>`，**零 `<div>`、零 `<style>`、零 `class=`、零 `flex`/`grid`**。
   - 外层设了背景色时，内层含字节点务必重复声明 `background-color`。
   - 需要配图时，在正文里放极简占位框（如 `【请在此插入相关图片1】`），并在其下方紧跟 `data-no-copy="true"` 的绘图 Prompt 提示块——**预览时可见，点击「复制到公众号」时脚本会自动剥离，不带进微信编辑器**。
4. 将生成的片段与元信息写入当前工作区临时目录 `./.wechat_work/`：
   - `./.wechat_work/body.html`：纯净 `<section id="wechat-article" ...>...</section>` 片段
   - `./.wechat_work/meta.json`：结构如下：
     ```json
     {
       "date": "2026-12-02",
       "archetype": "系统配置与避坑指南",
       "opening_type": "对话型-双人吐槽",
       "palette_name": "深松绿 #2C6E5B + 陶土橙 #B4531F",
       "share_summary": "给维护自己 Python 环境的人：三处设置加规则文件，拦住 AI 乱装包。",
       "title_candidates": [
         {"title": "...", "formula": "具体踩坑+动作按住", "reason": "...", "recommended": true},
         {"title": "...", "formula": "痛点直问", "reason": "...", "recommended": false},
         {"title": "...", "formula": "实测筛选", "reason": "...", "recommended": false}
       ],
       "image_prompts": [
         {"index": 1, "label": "三层权限关卡示意插画", "prompt": "..."}
       ]
     }
     ```

---

### 第四步：校验并构建可一键复制的成品 HTML

单独运行构建与校验脚本：
```bash
python3 "<skill_dir>/scripts/build_wechat_article.py" --body ./.wechat_work/body.html --meta ./.wechat_work/meta.json --out ./articles/YYYY-MM-DD_<slug>.html
```

- **若脚本报 `VALIDATION ERRORS`**（例如误用了 `<div>`、`display:flex`、`<pre>` 缺 `pre-wrap`）：**必须修正 `./.wechat_work/body.html` 后重新运行**，直到零报错通过。
- **若脚本报 `VALIDATION WARNINGS`**（例如漏写内层 `background-color` 或出现禁用套路词）：逐条检查，确属疏漏则改完重跑。
- 构建成功后，清理 `./.wechat_work/` 临时目录，只把干净的最终 HTML 文件留在 `./articles/` 中。

---

### 第五步：可选配图生成（仅在用户明确需要时）

- 默认只保留精确的绘图 Prompt，由用户自主生图或替换。
- 仅当用户要求“顺便把配图也画出来”时，将配图生成到 `./articles/images/YYYY-MM-DD_<slug>-1.png` 等路径，并在回复中一并给出文件链接。

---

### 第六步：交付汇报

回复用户时保持简练清晰，包含：
1. 生成文件的可点击链接：`./articles/YYYY-MM-DD_<slug>.html`
2. 3 个备选标题（标出推荐款及理由）+ 分享摘要
3. 脚本校验结果（字数统计、零报错通过或剩余提示）与配图数量
4. 一句使用提示：直接双击打开生成的 HTML 文件，点顶部「复制到公众号」即可粘贴到微信公众平台编辑器（顶部面板和绘图 Prompt 会自动过滤，不会带入正文）。
