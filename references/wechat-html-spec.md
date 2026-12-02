# 微信公众号 HTML 排版与视觉规范

本文档定义微信公众平台富文本编辑器的**硬性兼容红线**、**主题配色方案**与**配图 Prompt 规范**。`scripts/build_wechat_article.py` 会按这些规则做自动化校验。

---

## 一、硬性兼容红线（微信编辑器实测约束）

1. **容器标签**：
   - 所有布局容器一律用 `<section>`（可用 `<p>`、`<span>`、`<strong>`、`<code>`、`<table>`、`<tr>`、`<th>`、`<td>`），**严禁使用 `<div>`**（微信编辑器经常直接过滤 `<div>` 的背景色和边距）。
   - **严禁使用 `<hr>`**，分割线用细长纯色 `<section>` 模拟：
     ```html
     <section style="height:1px;background-color:#E2DDD1;font-size:0;line-height:0;">&nbsp;</section>
     ```
2. **全内联样式**：
   - 所有样式写在标签的 `style="..."` 中，**严禁 `<style>` 标签与 `class="..."` 属性**。
3. **背景色双保险（极重要）**：
   - 外层容器设置了 `background-color`（或 `background`）时，**内部每一个含文字的子 `<section>`、`<p>`、`<span>`、`<strong>`、`<code>` 都要显式声明相应的 `background-color`**。否则微信粘贴后常出现外层保留、内层文字背景变白块的割裂感。
4. **禁用依赖父宽度的横向布局**：
   - **严禁** `display:flex`、`display:inline-flex`、`display:grid`、`display:inline-grid`、`justify-content`、`align-items`、`float`。
   - 公众号实际编辑区宽度常比桌面浏览器窄，这类布局粘贴后会出现元素错位或“逐行右移楼梯状”。
   - 同一行需要多色拼接（如公式各部分、高亮词组）时，一律用普通行内 `<span>` 顺序平铺，靠文字自然换行。
5. **公式与单行代码字号上限**：
   - 需要尽量在一行内展示的公式、命令或行内代码，字号不超过 **18–20px**（日常行内代码建议 **13–14px**）。
6. **行内代码与多行代码块**：
   - **行内代码**：
     ```html
     <code style="font-size:14px;background-color:#EFEDE6;padding:1px 5px;border-radius:3px;font-family:Consolas,monospace;color:#3A362F;">pip install</code>
     ```
   - **多行代码 / 配置 / 提示词卡片**：
     - 必须用 `<section>` 或 `<pre>` 包裹，并强制包含：
       `white-space: pre-wrap; word-wrap: break-word; font-family: Consolas, monospace;`
     - 代码缩进尽量用 `&nbsp;`，换行用 `<br>`，防止微信编辑器吞掉连续空格和换行。
     - 代码块配色：深色技术帖可用高对比深色底（如 `#1E222A` 配高对比亮字），纸感浅色技术帖可用温润浅底卡（如 `#EFEDE6`）或深色代码块，保持整体和谐。
7. **表格规范**：
   - 使用 `<table>`，表头背景色直接写在 `<th>` 上，每个 `<th>` / `<td>` 都完整声明 `padding`、`border`、`background-color`、`color`、`line-height`、`font-size`、`text-align`。
   - 外层包裹 `<section style="overflow-x:auto;...">`。

---

## 二、排版结构与阅读节奏

- **最外层主容器**：`<section id="wechat-article" style="max-width:677px;margin:0 auto;background-color:...;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Helvetica Neue',sans-serif;">`
- **头部区域**：小分类标签 → 大标题（24–26px，加粗，行高 1.4 左右）→ 一句话副标题（14–15px，浅灰）→ 短强调色横线（`width:56px;height:3px;`）。
- **对话气泡区**（仅对话开场时使用）：
  - 提问人靠左（浅中性底、不对称圆角 `4px 14px 14px 14px`）、回答人靠右（浅主色底、不对称圆角 `14px 4px 14px 14px`）；注意**不用 `flex`**，用块级 `<section>` + `text-align:right` / `display:inline-block;max-width:88%;text-align:left;` 或独立气泡块实现。
  - 说话人姓名用 12px 浅灰色放在气泡上方。
- **小标题**：18–21px 加粗，配合 `display:inline-block;border-bottom:2px solid <主色>;padding-bottom:4px;` 做视觉锚点（下划线只贴合文字宽度）。
- **正文**：字号 **15–16px**，行高 **1.8–1.9**，段落间距舒适，保证手机端单手滑动易读。
- **提示框与警示框**：
  - **操作 / 重点提示框**：浅主色底 + 3–4px 左侧主色边框 + 右侧小圆角。
  - **翻车 / 风险警示框**：浅警示色底 + 3–4px 左侧警示色边框 + 醒目小标签（如「踩过的坑」「注意」）。
- **结尾区**：细长分割线 + 回扣开头的句子 + **整句加粗动作口诀** + 浅色小字互动问句。

---

## 三、主题配色库（按主题选色，避开最近 2 篇主色）

每篇文章**至少准备两套语义色**：一套用于正常讲解 / 正向操作，一套用于风险 / 翻车 / 漏洞警示。默认推荐耐读的**纸感浅色底**，极客/娱乐类轻量小技巧也可选高对比深色底。

| 方案名 | 底色 | 主色（正向/标题锚点） | 辅底（操作提示框） | 警示色（翻车/风险） | 警示框底色 | 适用题材 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **温润纸感 · 深松绿** | `#FBFAF7` | `#2C6E5B` | `#F0F5F2` / `#E4EFEA` | `#B4531F`（陶土橙） | `#FBF0EA` | AI 配置、工程实践、工作流 |
| **清新效率 · 表格绿** | `#F7F6F0` | `#1E7B4F` | `#E6F2EB` | `#C2570C`（暖橙红） | `#FBEBDD` | Excel、提示词、日常提效 |
| **理性文档 · 藏青蓝** | `#F8FAFC` | `#2557A7` | `#EEF4FC` | `#C84B31`（砖红） | `#FDF1EE` | 开发工具、命令行、架构拆解 |
| **沉稳石板 · 墨青** | `#F6F7F5` | `#2E5E6E` | `#EBF2F4` | `#B85D19`（琥珀棕） | `#FCF2EA` | 数据分析、自动化脚本 |
| **极客暗夜 · 荧光橙** | `#0D0D0D` | `#FF9A0A` | `#1A1A1A` | `#FF5A4F`（珊瑚红） | `#2A1614` | 趣味小工具、深夜极客技巧 |

---

## 四、配图占位与绘图 Prompt 规范

不要为了配图而强行塞图，只在“有图能一秒看懂结构对比或状态流转”的位置加图。

### 关键设计：预览可见、复制不带走

为了让你在浏览器预览时能对照上下文检查绘图 Prompt，同时点「复制到公众号」时**不用手动去微信编辑器里删掉一大段 Prompt 文字**：

- **插图占位框**：留在正文里，简短清晰，方便你在公众号编辑器里选中直接替换图片：
  ```html
  <section style="margin:20px 0 6px 0;padding:14px;border:1px dashed #D8D3C7;border-radius:8px;text-align:center;background-color:#F5F3ED;">
    <section style="font-size:13px;color:#8C8677;line-height:1.6;background-color:#F5F3ED;">【请在此插入相关图片1】</section>
    <section style="font-size:11px;color:#B3AD9E;line-height:1.6;margin-top:4px;background-color:#F5F3ED;">三层权限关卡示意插画</section>
  </section>
  ```
- **内联绘图 Prompt 提示（加 `data-no-copy="true"`）**：紧跟在占位框下面，复制脚本会自动剥离带 `data-no-copy="true"` 的节点（除非用户勾选“保留 Prompt”），同时也会汇总到顶部面板供一键复制：
  ```html
  <section data-no-copy="true" style="margin:0 0 18px 0;padding:10px 12px;border-radius:6px;background-color:#F2EFE9;font-size:12px;color:#7A7469;line-height:1.65;">
    <strong style="color:#5E584E;background-color:#F2EFE9;">绘图 Prompt（复制到公众号时会自动过滤）：</strong>……
  </section>
  ```

### 绘图 Prompt 写作要求

1. **画的是概念/原理示意插画，不复刻真实软件截图**（避免 AI 生成乱码菜单和歪斜 UI）。
2. 写清 **5 个要素**：画风（扁平矢量 / 极简概念 / 3D 软陶 / 杂志插画等）、画幅比例（`16:9` 或 `3:2`）、背景与主色（直接给出与文章一致的十六进制色号）、构图与元素空间位置、文字约束（尽量无文字或仅保留 1 个短英文缩写如 `GIF` / `AI`）。
3. 风格要求：留白充足、线条克制、有设计感，不要粗糙的方块、默认剪贴画箭头和生硬色块。
