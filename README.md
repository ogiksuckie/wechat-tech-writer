# wechat-tech-writer

一个用于生成**去 AI 味、兼容微信公众号编辑器**技术贴的 Agent Skill。

将零散技术笔记、配置经验、脚本/工作流或截图直接整理成**工作区内的单文件 HTML**：双击即可预览，内置顶部一键复制栏，可直接粘贴进微信公众号编辑器，无需中间模板文件或手动搬运归档。

## 核心特性

- **单文件直接可复制**：每个输出文件都内置「复制到公众号」「复制到笔记」「复制纯净 HTML」按钮及备选标题、分享摘要、配图 Prompt 面板，彻底省去 `content.html` + 复制工具的中转流程。
- **绘图 Prompt 预览可见、复制不带走**：正文占位框下方的绘图 Prompt 自动标记 `data-no-copy="true"`，并在顶部面板汇总供一键复制；点「复制到公众号」时自动剥离，避免把 Prompt 粘贴进公众号草稿。
- **自动避重历史扫描**：支持 `--scan-history <dir>` 自动读取过往输出文章的开场类型与主题配色，避免连续撞车。
- **微信编辑器兼容性硬校验**：内置零依赖 Python 3 脚本自动拦截 `<div>`、`<style>`、`class=`、`display:flex/grid`、`float`、`<hr>` 及缺少 `white-space: pre-wrap` 的 `<pre>` 等微信编辑器常见坑。
- **去 AI 味写作规范（3.0）**：覆盖单点小技巧、多方法对比、系统配置/避坑指南、提示词/模板分享 4 类结构骨架，禁用“一文搞懂”“保姆级”“效率提升N倍”等套路表达。

## 目录结构

```text
wechat-tech-writer/
├── SKILL.md                          # Agent Skill 主流程与触发说明
├── references/
│   ├── writing-guide.md              # 3.0 写作方法论、标题公式、开场库与去 AI 味红线
│   └── wechat-html-spec.md           # 微信编辑器 HTML 兼容规范、配色库与绘图 Prompt 规范
└── scripts/
    └── build_wechat_article.py       # 零依赖校验、Prompt 提取与单文件构建脚本
```

## 快速使用（脚本独立调用）

```bash
# 1. 扫描工作区历史文章的开场与主色
python3 scripts/build_wechat_article.py --scan-history ./articles

# 2. 校验 HTML 片段并构建可一键复制的单文件成品
python3 scripts/build_wechat_article.py \
  --body ./.wechat_work/body.html \
  --meta ./.wechat_work/meta.json \
  --out ./articles/2026-12-02_example.html
```

## 依赖

- Python 3.8+（仅使用标准库，零第三方依赖）
