#!/usr/bin/env python3
"""
WeChat Official Account Technical Article Validator & Self-Contained Builder.

Zero external dependencies (Python 3 standard library only).
1) --scan-history <dir>: Inspect recent generated HTML articles in workspace to
   report previously used opening types and color palettes.
2) --body <frag.html> --meta <meta.json> --out <article.html>: Validate WeChat
   editor HTML compatibility and assemble a self-contained, directly copyable
   single-file HTML (preview + one-click copy + candidate titles/prompts).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


FORBIDDEN_TAGS = {"div", "style", "hr", "script"}
FORBIDDEN_STYLE_PATTERNS = [
    (re.compile(r"display\s*:\s*(?:inline-)?flex\b", re.I), "禁用 display:flex / inline-flex（公众号编辑器易错位）"),
    (re.compile(r"display\s*:\s*(?:inline-)?grid\b", re.I), "禁用 display:grid / inline-grid（公众号编辑器易错位）"),
    (re.compile(r"justify-content\s*:", re.I), "禁用 justify-content（依赖弹性布局）"),
    (re.compile(r"align-items\s*:", re.I), "禁用 align-items（依赖弹性布局）"),
    (re.compile(r"\bfloat\s*:", re.I), "禁用 float 浮动布局（粘贴后易变成楼梯状错位）"),
]
BANNED_CLICHES = [
    "绝绝子",
    "干货满满",
    "建议收藏",
    "太香了",
    "颠覆",
    "炸裂",
    "神器",
    "保姆级",
    "一文搞懂",
    "希望对你有帮助",
    "点赞关注转发",
    "难道要",
    "就这？",
    "这么简单？",
]


class WeChatHTMLValidator(HTMLParser):
    """Parse and validate a WeChat-compatible inline-styled HTML fragment."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.root_tag: str | None = None
        self.root_style: str = ""
        self.root_has_bg: bool = False
        self.depth: int = 0
        self.text_chunks: list[str] = []
        self.missing_bg_count: int = 0
        self.in_no_copy_depth: int = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        style = attr_map.get("style", "")
        is_no_copy = attr_map.get("data-no-copy", "").lower() == "true"

        if self.root_tag is None:
            self.root_tag = tag_l
            self.root_style = style
            self.root_has_bg = bool(re.search(r"background(?:-color)?\s*:", style, re.I))
            if tag_l != "section":
                self.errors.append(f"根节点必须为 <section>，当前为 <{tag_l}>")
            if not re.search(r"max-width\s*:\s*677px", style, re.I):
                self.warnings.append("根 <section> 建议设置 max-width:677px 以贴合公众号手机阅读宽度")

        if is_no_copy or self.in_no_copy_depth > 0:
            self.in_no_copy_depth += 1

        self.depth += 1

        if tag_l in FORBIDDEN_TAGS:
            self.errors.append(f"禁用标签 <{tag_l}>（请改用 <section> 或模拟分割线）")

        if "class" in attr_map and attr_map["class"].strip():
            self.errors.append(f"<{tag_l}> 包含 class=\"{attr_map['class']}\"，微信编辑器会剥离 class，请全部改为行内 style")

        for pat, msg in FORBIDDEN_STYLE_PATTERNS:
            if pat.search(style):
                self.errors.append(f"<{tag_l}> 样式违规：{msg}")

        if tag_l == "pre":
            if not re.search(r"white-space\s*:\s*pre-wrap", style, re.I):
                self.errors.append("<pre> 必须包含 white-space: pre-wrap; 以防止微信吞掉换行")
            if not re.search(r"(?:word-wrap|overflow-wrap)\s*:\s*break-word", style, re.I):
                self.errors.append("<pre> 必须包含 word-wrap: break-word; 以防止长代码撑破手机屏幕")

        if tag_l == "code":
            fs_match = re.search(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", style, re.I)
            if fs_match and float(fs_match.group(1)) > 20:
                self.warnings.append(f"<code> 字号 {fs_match.group(1)}px 偏大（建议 <= 20px，防止窄屏拆行错位）")

        if (
            self.root_has_bg
            and self.in_no_copy_depth == 0
            and tag_l in {"p", "td", "th"}
            and not re.search(r"background(?:-color)?\s*:", style, re.I)
        ):
            self.missing_bg_count += 1

    def handle_endtag(self, tag: str) -> None:
        if self.depth > 0:
            self.depth -= 1
        if self.in_no_copy_depth > 0:
            self.in_no_copy_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.in_no_copy_depth == 0:
            self.text_chunks.append(data)

    def finalize(self) -> dict[str, Any]:
        plain_text = "".join(self.text_chunks)
        if self.missing_bg_count > 0:
            self.warnings.append(
                f"检测到 {self.missing_bg_count} 个 <p>/<td>/<th> 未显式重复声明 background-color，建议补全以防微信吞掉背景色"
            )

        found_cliches = [word for word in BANNED_CLICHES if word in plain_text]
        if found_cliches:
            self.warnings.append(f"正文检测到疑似套路/AI味用词：{', '.join(found_cliches)}")

        cjk_count = len(re.findall(r"[\u4e00-\u9fff]", plain_text))
        word_count = cjk_count + len(re.findall(r"\b[A-Za-z0-9_]+\b", plain_text))
        return {
            "errors": self.errors,
            "warnings": self.warnings,
            "cjk_count": cjk_count,
            "word_count": word_count,
            "plain_text": plain_text,
        }


def parse_top_comment_or_meta(html_text: str) -> dict[str, str]:
    """Extract opening type, palette, and title from a generated HTML file."""
    meta_match = re.search(
        r'<script[^>]+id=["\']article-meta["\'][^>]*>(.*?)</script>',
        html_text,
        re.S | re.I,
    )
    if meta_match:
        try:
            data = json.loads(meta_match.group(1))
            return {
                "opening_type": str(data.get("opening_type", "")),
                "palette_name": str(data.get("palette_name", "")),
                "title": str(data.get("recommended_title", "")),
                "date": str(data.get("date", "")),
            }
        except json.JSONDecodeError:
            pass

    comment_match = re.search(r"<!--\s*(开场：[^>]+?)\s*-->", html_text)
    if comment_match:
        parts = [seg.strip() for seg in comment_match.group(1).split("；") if seg.strip()]
        parsed: dict[str, str] = {"opening_type": "", "palette_name": "", "title": "", "date": ""}
        extra_colors: list[str] = []
        for part in parts:
            if part.startswith("开场："):
                parsed["opening_type"] = part[len("开场："):].strip()
            elif part.startswith("主色："):
                parsed["palette_name"] = part[len("主色："):].strip()
            elif part.startswith("警示色："):
                extra_colors.append(part[len("警示色："):].strip())
            elif part.startswith("标题："):
                parsed["title"] = part[len("标题："):].strip()
        if extra_colors and parsed["palette_name"]:
            parsed["palette_name"] = f"{parsed['palette_name']} + {' + '.join(extra_colors)}"
        return parsed
    return {}


def scan_history(history_dir: Path, limit: int = 8) -> int:
    if not history_dir.exists():
        print(f"历史目录不存在（将作为新目录使用）：{history_dir}")
        return 0

    files = sorted(
        [p for p in history_dir.glob("*.html") if p.is_file()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not files:
        print(f"目录 {history_dir} 下暂无历史 HTML 文章。")
        return 0

    print(f"最近 {min(len(files), limit)} 篇公众号文章记录（{history_dir}）：")
    for p in files[:limit]:
        try:
            head = p.read_text(encoding="utf-8", errors="replace")[:8000]
        except OSError:
            continue
        info = parse_top_comment_or_meta(head)
        opening = info.get("opening_type") or "未记录"
        palette = info.get("palette_name") or "未记录"
        title = info.get("title") or p.stem
        print(f"- {p.name} | 开场: {opening} | 主色: {palette} | 标题: {title}")
    return 0


PROMPT_TEXT_RE = re.compile(
    r"^\s*(?:绘画|绘图)\s*(?:prompt|提示词)(?:（[^）]*）|\([^)]*\))?\s*[：:]\s*",
    re.I,
)
PLACEHOLDER_RE = re.compile(r"【请在此插入相关图片\s*(\d*)(?:[：:]\s*([^】]+))?[^】]*】")


class PromptBlockScanner(HTMLParser):
    """Locate prompt <section>/<p> blocks and their byte/char spans in the HTML fragment."""

    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=True)
        self.source = source
        self.line_starts = [0]
        for idx, ch in enumerate(source):
            if ch == "\n":
                self.line_starts.append(idx + 1)
        self.stack: list[dict[str, Any]] = []
        self.matches: list[dict[str, Any]] = []

    def _offset(self) -> int:
        line, col = self.getpos()
        if line - 1 < len(self.line_starts):
            return self.line_starts[line - 1] + col
        return len(self.source)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l not in {"section", "p"}:
            return
        start_off = self._offset()
        raw_tag = self.get_starttag_text() or ""
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        self.stack.append(
            {
                "tag": tag_l,
                "start": start_off,
                "tag_end": start_off + len(raw_tag),
                "no_copy": attr_map.get("data-no-copy", "").lower() == "true",
                "text": [],
            }
        )

    def handle_data(self, data: str) -> None:
        for node in self.stack:
            node["text"].append(data)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l not in {"section", "p"}:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag_l:
                node = self.stack.pop(i)
                full_text = "".join(node["text"]).strip()
                end_off = self._offset()
                is_placeholder_parent = "【请在此插入相关图片" in full_text
                is_prompt = bool(PROMPT_TEXT_RE.match(full_text))
                if not is_placeholder_parent and (node["no_copy"] or is_prompt):
                    # Replace any child match enclosed inside this container
                    self.matches = [
                        m for m in self.matches if not (m["start"] >= node["start"] and m["end"] <= end_off)
                    ]
                    self.matches.append(
                        {
                            "start": node["start"],
                            "tag_end": node["tag_end"],
                            "end": end_off,
                            "no_copy": node["no_copy"],
                            "raw_text": full_text,
                        }
                    )
                break


def extract_and_tag_prompts(
    fragment: str, meta_prompts: list[dict[str, Any]]
) -> tuple[str, list[dict[str, Any]]]:
    """Auto-discover all prompt blocks in the body, ensure data-no-copy='true', and merge with meta."""
    scanner = PromptBlockScanner(fragment)
    scanner.feed(fragment)
    scanner.close()

    matches = sorted(scanner.matches, key=lambda m: m["start"])
    if not matches:
        return fragment, meta_prompts

    meta_by_index = {
        int(item["index"]): item
        for item in meta_prompts
        if isinstance(item, dict) and str(item.get("index", "")).isdigit()
    }

    # Inject data-no-copy="true" on prompt blocks that lack it (from back to front)
    updated_fragment = fragment
    for m in reversed(matches):
        if not m["no_copy"]:
            insert_pos = m["tag_end"] - 1
            updated_fragment = (
                updated_fragment[:insert_pos] + ' data-no-copy="true"' + updated_fragment[insert_pos:]
            )

    extracted: list[dict[str, Any]] = []
    for pos, m in enumerate(matches, start=1):
        lookback = fragment[max(0, m["start"] - 600) : m["start"]]
        ph_matches = list(PLACEHOLDER_RE.finditer(lookback))
        img_idx = pos
        label = ""
        if ph_matches:
            last_ph = ph_matches[-1]
            if last_ph.group(1):
                img_idx = int(last_ph.group(1))
            if last_ph.group(2):
                label = last_ph.group(2).strip()
            else:
                # Check short text right after placeholder up to prompt start
                after_ph = re.sub(r"<[^>]+>", "\n", lookback[last_ph.end() :])
                caption_lines = [ln.strip() for ln in after_ph.splitlines() if ln.strip()]
                if caption_lines:
                    label = caption_lines[0]

        meta_item = meta_by_index.get(img_idx)
        if not label and meta_item:
            label = str(meta_item.get("label", "")).strip()
        if not label:
            label = f"相关图片 {img_idx}"

        clean_prompt = PROMPT_TEXT_RE.sub("", m["raw_text"]).strip()
        extracted.append({"index": img_idx, "label": label, "prompt": clean_prompt})

    # Keep any extra meta_prompts whose index didn't appear in body
    found_indices = {int(item["index"]) for item in extracted}
    for item in meta_prompts:
        if isinstance(item, dict):
            idx_val = item.get("index")
            if isinstance(idx_val, int) and idx_val not in found_indices:
                extracted.append(item)

    extracted.sort(key=lambda item: int(item.get("index", 999)))
    return updated_fragment, extracted


def ensure_root_section_id(fragment: str) -> str:
    """Ensure the outermost <section ...> carries id='wechat-article'."""
    stripped = fragment.strip()
    match = re.match(r"^((?:<!--.*?-->\s*)*)<section\b([^>]*)>", stripped, re.S | re.I)
    if not match:
        return stripped
    prefix, attrs = match.group(1), match.group(2)
    cleaned_attrs = re.sub(r'\s+id\s*=\s*(?:"[^"]*"|\'[^\']*\'|\S+)', "", attrs, flags=re.I)
    rest = stripped[match.end():]
    return f'{prefix}<section id="wechat-article"{cleaned_attrs}>{rest}'


def extract_recommended_title(meta: dict[str, Any]) -> str:
    candidates = meta.get("title_candidates") or []
    for item in candidates:
        if isinstance(item, dict) and item.get("recommended"):
            return str(item.get("title", "")).strip()
    if candidates and isinstance(candidates[0], dict):
        return str(candidates[0].get("title", "")).strip()
    return str(meta.get("title", "未命名技术贴")).strip()


def build_title_cards_html(candidates: list[dict[str, Any]]) -> str:
    if not candidates:
        return '<div class="muted">未提供备选标题</div>'
    rows: list[str] = []
    for idx, item in enumerate(candidates, start=1):
        title = str(item.get("title", "")).strip()
        formula = str(item.get("formula", "")).strip()
        reason = str(item.get("reason", "")).strip()
        is_rec = bool(item.get("recommended"))
        rec_badge = '<span class="badge badge-rec">推荐</span>' if is_rec else f'<span class="badge">备选 {idx}</span>'
        formula_badge = f'<span class="badge badge-formula">{html.escape(formula)}</span>' if formula else ""
        rows.append(
            f"""
            <div class="title-item {'is-rec' if is_rec else ''}">
              <div class="title-main">
                <div class="title-badges">{rec_badge}{formula_badge}</div>
                <div class="title-text">{html.escape(title)}</div>
                {f'<div class="title-reason">{html.escape(reason)}</div>' if reason else ''}
              </div>
              <button type="button" class="mini-btn" data-copy-text="{html.escape(title, quote=True)}" onclick="copyPlainFromAttr(this)">复制标题</button>
            </div>
            """.strip()
        )
    return "\n".join(rows)


def build_prompt_cards_html(prompts: list[dict[str, Any]]) -> str:
    if not prompts:
        return '<div class="muted">本篇未设置配图 Prompt</div>'
    rows: list[str] = []
    for idx, item in enumerate(prompts, start=1):
        label = str(item.get("label") or f"图片 {item.get('index', idx)}").strip()
        prompt = str(item.get("prompt", "")).strip()
        rows.append(
            f"""
            <div class="prompt-item">
              <div class="prompt-head">
                <span class="prompt-label">图 {html.escape(str(item.get('index', idx)))} · {html.escape(label)}</span>
                <button type="button" class="mini-btn" data-copy-text="{html.escape(prompt, quote=True)}" onclick="copyPlainFromAttr(this)">复制 Prompt</button>
              </div>
              <div class="prompt-body">{html.escape(prompt)}</div>
            </div>
            """.strip()
        )
    return "\n".join(rows)


def render_document(fragment: str, meta: dict[str, Any], stats: dict[str, Any]) -> str:
    recommended_title = extract_recommended_title(meta)
    share_summary = str(meta.get("share_summary", "")).strip()
    opening_type = str(meta.get("opening_type", "未指定")).strip()
    palette_name = str(meta.get("palette_name", "未指定")).strip()
    archetype = str(meta.get("archetype", "技术实战")).strip()
    date_str = str(meta.get("date", "")).strip()
    candidates = meta.get("title_candidates") or []
    prompts = meta.get("image_prompts") or []

    embedded_meta = {
        "recommended_title": recommended_title,
        "share_summary": share_summary,
        "opening_type": opening_type,
        "palette_name": palette_name,
        "archetype": archetype,
        "date": date_str,
        "word_count": stats.get("cjk_count", 0),
    }

    article_fragment = ensure_root_section_id(fragment)
    # Remove any leading comment inside the fragment so line 1 holds canonical metadata comment
    article_fragment_clean = re.sub(r"^(?:\s*<!--.*?-->\s*)+", "", article_fragment, flags=re.S)

    top_comment = f"<!-- 开场：{opening_type}；主色：{palette_name}；标题：{recommended_title} -->"
    title_cards_html = build_title_cards_html(candidates)
    prompt_cards_html = build_prompt_cards_html(prompts)
    summary_escaped = html.escape(share_summary)
    summary_attr = html.escape(share_summary, quote=True)
    embedded_meta_json = json.dumps(embedded_meta, ensure_ascii=False).replace("</", "<\\/")

    return f"""{top_comment}
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(recommended_title)} · 公众号预览与复制</title>
<style>
  :root {{
    --bg: #EAE8E1;
    --card: #FFFFFF;
    --border: #DCD8CE;
    --text: #1F2328;
    --muted: #656D76;
    --primary: #1E7B4F;
    --primary-hover: #17623E;
    --rec-bg: #EBF7F0;
    --rec-border: #A8DBC0;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0 16px 48px 16px;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Helvetica Neue', sans-serif;
  }}
  .workbench {{
    max-width: 720px;
    margin: 0 auto;
  }}
  .toolbar-wrap {{
    position: sticky;
    top: 0;
    z-index: 100;
    padding: 12px 0 10px 0;
    background: var(--bg);
  }}
  .toolbar {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 14px;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
  }}
  .toolbar-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
  }}
  .btn-group {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }}
  button.btn-primary {{
    background: var(--primary);
    color: #fff;
    border: none;
    padding: 9px 16px;
    border-radius: 7px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
  }}
  button.btn-primary:hover {{ background: var(--primary-hover); }}
  button.btn-secondary {{
    background: #F4F3EF;
    color: #2B2F36;
    border: 1px solid var(--border);
    padding: 8px 12px;
    border-radius: 7px;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
  }}
  button.btn-secondary:hover {{ background: #E7E4DC; }}
  .toolbar-sub {{
    margin-top: 8px;
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
    font-size: 12px;
    color: var(--muted);
  }}
  .status-ok {{ color: var(--primary); font-weight: 600; }}
  .status-err {{ color: #C0392B; font-weight: 600; }}
  .toggle-label {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    cursor: pointer;
    user-select: none;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
    margin: 8px 0 18px 0;
  }}
  .panel summary {{
    cursor: pointer;
    font-size: 14px;
    font-weight: 600;
    color: var(--text);
    list-style: none;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .panel summary::-webkit-details-marker {{ display: none; }}
  .panel-body {{
    margin-top: 14px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }}
  .meta-pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 12px;
  }}
  .pill {{
    background: #F4F3EF;
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 3px 10px;
    color: #424A53;
  }}
  .block-title {{
    font-size: 12px;
    font-weight: 700;
    color: var(--muted);
    margin-bottom: 6px;
    letter-spacing: 0.5px;
  }}
  .title-item {{
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
    padding: 9px 11px;
    border: 1px solid var(--border);
    border-radius: 8px;
    margin-bottom: 8px;
    background: #FAF9F6;
  }}
  .title-item.is-rec {{
    background: var(--rec-bg);
    border-color: var(--rec-border);
  }}
  .title-badges {{ display: flex; gap: 6px; margin-bottom: 4px; }}
  .badge {{
    display: inline-block;
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 4px;
    background: #E5E7EB;
    color: #374151;
  }}
  .badge-rec {{ background: var(--primary); color: #fff; font-weight: 600; }}
  .badge-formula {{ background: #ECE9E0; color: #57534E; }}
  .title-text {{ font-size: 14px; font-weight: 600; color: var(--text); line-height: 1.45; }}
  .title-reason {{ font-size: 12px; color: var(--muted); margin-top: 3px; line-height: 1.5; }}
  .summary-box {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: #FAF9F6;
    font-size: 13px;
    line-height: 1.6;
  }}
  .prompt-item {{
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: #FAF9F6;
    margin-bottom: 8px;
  }}
  .prompt-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 6px;
  }}
  .prompt-label {{ font-size: 12px; font-weight: 600; color: var(--text); }}
  .prompt-body {{ font-size: 12px; color: #4B5563; line-height: 1.65; }}
  .mini-btn {{
    flex-shrink: 0;
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    cursor: pointer;
    color: var(--text);
  }}
  .mini-btn:hover {{ background: #F3F4F6; }}
  .muted {{ font-size: 12px; color: var(--muted); }}
  .preview-shell {{
    max-width: 677px;
    margin: 0 auto;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08);
    border-radius: 4px;
    overflow: hidden;
  }}
</style>
</head>
<body>
  <div class="workbench">
    <div class="toolbar-wrap">
      <div class="toolbar">
        <div class="toolbar-row">
          <div class="btn-group">
            <button type="button" class="btn-primary" onclick="copyWeChat('公众号')">复制到公众号</button>
            <button type="button" class="btn-secondary" onclick="copyWeChat('Notion / Obsidian')">复制到笔记</button>
            <button type="button" class="btn-secondary" onclick="copyRawHtml()">复制纯净 HTML</button>
          </div>
          <label class="toggle-label" style="font-size:12px;color:#57534E;">
            <input type="checkbox" id="keepPrompts">
            复制时保留绘图 Prompt
          </label>
        </div>
        <div class="toolbar-sub">
          <span id="status">就绪：点击「复制到公众号」，可直接去微信公众平台编辑器粘贴（工具栏和绘图 Prompt 不会带入）</span>
          <span>正文约 {stats.get('cjk_count', 0)} 字</span>
        </div>
      </div>
    </div>

    <details class="panel" open>
      <summary>
        <span>标题备选 / 分享摘要 / 配图 Prompt（点击展开或收起）</span>
        <span class="muted">▾</span>
      </summary>
      <div class="panel-body">
        <div class="meta-pills">
          <span class="pill">结构：{html.escape(archetype)}</span>
          <span class="pill">开场：{html.escape(opening_type)}</span>
          <span class="pill">配色：{html.escape(palette_name)}</span>
        </div>
        <div>
          <div class="block-title">备选标题（3选1）</div>
          {title_cards_html}
        </div>
        <div>
          <div class="block-title">分享摘要（{len(share_summary)} 字）</div>
          <div class="summary-box">
            <span>{summary_escaped or '（未填写）'}</span>
            {f'<button type="button" class="mini-btn" data-copy-text="{summary_attr}" onclick="copyPlainFromAttr(this)">复制摘要</button>' if share_summary else ''}
          </div>
        </div>
        <div>
          <div class="block-title">配图与绘图 Prompt 清单</div>
          {prompt_cards_html}
        </div>
      </div>
    </details>

    <div class="preview-shell">
{article_fragment_clean}
    </div>
  </div>

  <script id="article-meta" type="application/json">{embedded_meta_json}</script>
  <script>
    const statusEl = document.getElementById('status');

    function setStatus(msg, ok) {{
      statusEl.textContent = msg;
      statusEl.className = ok === undefined ? '' : (ok ? 'status-ok' : 'status-err');
    }}

    function stripComments(node) {{
      const walker = document.createTreeWalker(node, NodeFilter.SHOW_COMMENT);
      const toRemove = [];
      while (walker.nextNode()) {{
        toRemove.push(walker.currentNode);
      }}
      toRemove.forEach(n => n.parentNode && n.parentNode.removeChild(n));
    }}

    function buildCleanArticleClone() {{
      const article = document.getElementById('wechat-article');
      if (!article) return null;
      const clone = article.cloneNode(true);
      clone.removeAttribute('id');
      const keepPrompts = document.getElementById('keepPrompts').checked;
      if (!keepPrompts) {{
        clone.querySelectorAll('[data-no-copy="true"]').forEach(el => el.remove());
      }} else {{
        clone.querySelectorAll('[data-no-copy="true"]').forEach(el => el.removeAttribute('data-no-copy'));
      }}
      stripComments(clone);
      return clone;
    }}

    async function writeRichClipboard(clone) {{
      const htmlString = clone.outerHTML;
      const tempHost = document.createElement('div');
      tempHost.style.position = 'fixed';
      tempHost.style.left = '-99999px';
      tempHost.style.top = '0';
      tempHost.appendChild(clone);
      document.body.appendChild(tempHost);
      const plainString = tempHost.innerText || tempHost.textContent || '';

      try {{
        if (navigator.clipboard && window.ClipboardItem) {{
          try {{
            const item = new ClipboardItem({{
              'text/html': new Blob([htmlString], {{ type: 'text/html' }}),
              'text/plain': new Blob([plainString], {{ type: 'text/plain' }})
            }});
            await navigator.clipboard.write([item]);
            return true;
          }} catch (e) {{
            // fallback to execCommand below
          }}
        }}
        const range = document.createRange();
        range.selectNode(tempHost.firstChild);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        const ok = document.execCommand('copy');
        sel.removeAllRanges();
        return ok;
      }} finally {{
        document.body.removeChild(tempHost);
      }}
    }}

    async function copyWeChat(target) {{
      const clone = buildCleanArticleClone();
      if (!clone) {{
        setStatus('未找到文章正文容器 #wechat-article', false);
        return;
      }}
      const ok = await writeRichClipboard(clone);
      setStatus(ok ? ('已复制排版内容，去' + target + '编辑器直接粘贴即可') : '复制失败，请尝试框选正文或使用「复制纯净 HTML」', ok);
    }}

    async function copyRawHtml() {{
      const clone = buildCleanArticleClone();
      if (!clone) return;
      const htmlString = clone.outerHTML;
      try {{
        await navigator.clipboard.writeText(htmlString);
        setStatus('已复制纯净 <section> HTML 源码', true);
      }} catch (e) {{
        const ta = document.createElement('textarea');
        ta.value = htmlString;
        document.body.appendChild(ta);
        ta.select();
        const ok = document.execCommand('copy');
        document.body.removeChild(ta);
        setStatus(ok ? '已复制纯净 <section> HTML 源码' : '复制失败', ok);
      }}
    }}

    async function copyPlainFromAttr(btn) {{
      const text = btn.getAttribute('data-copy-text') || '';
      const orig = btn.textContent;
      try {{
        await navigator.clipboard.writeText(text);
      }} catch (e) {{
        const ta = document.createElement('textarea');
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
      }}
      btn.textContent = '已复制';
      setStatus('已复制：' + text.slice(0, 32) + (text.length > 32 ? '…' : ''), true);
      setTimeout(() => {{ btn.textContent = orig; }}, 1400);
    }}
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate WeChat HTML fragment and build self-contained copyable article.")
    parser.add_argument("--scan-history", type=Path, help="Scan existing HTML articles in a directory for opening/palette history.")
    parser.add_argument("--body", type=Path, help="Path to pure WeChat <section> HTML fragment.")
    parser.add_argument("--meta", type=Path, help="Path to JSON metadata file (titles, summary, opening, palette, prompts).")
    parser.add_argument("--out", type=Path, help="Output self-contained HTML file path.")
    parser.add_argument("--allow-errors", action="store_true", help="Write output even if structural HTML errors exist.")
    args = parser.parse_args()

    if args.scan_history is not None:
        return scan_history(args.scan_history)

    if not args.body or not args.meta or not args.out:
        parser.error("Build mode requires --body, --meta, and --out (or use --scan-history <dir>).")

    if args.out.is_symlink():
        print(f"ERROR: Refusing to write through symlink: {args.out}", file=sys.stderr)
        return 2

    fragment = args.body.read_text(encoding="utf-8")
    meta = json.loads(args.meta.read_text(encoding="utf-8"))

    fragment, merged_prompts = extract_and_tag_prompts(fragment, meta.get("image_prompts") or [])
    meta["image_prompts"] = merged_prompts

    validator = WeChatHTMLValidator()
    validator.feed(fragment)
    validator.close()
    stats = validator.finalize()

    share_summary = str(meta.get("share_summary", "")).strip()
    if len(share_summary) > 50:
        stats["warnings"].append(f"分享摘要长度 {len(share_summary)} 字，建议压缩到 50 字以内")

    if stats["errors"]:
        print("VALIDATION ERRORS:", file=sys.stderr)
        for err in stats["errors"]:
            print(f"  [ERROR] {err}", file=sys.stderr)
    if stats["warnings"]:
        print("VALIDATION WARNINGS:")
        for warn in stats["warnings"]:
            print(f"  [WARN] {warn}")

    if stats["errors"] and not args.allow_errors:
        print("Aborted build due to HTML compatibility errors. Fix them and re-run.", file=sys.stderr)
        return 1

    output_html = render_document(fragment, meta, stats)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(output_html, encoding="utf-8")
    print(f"OK: Built {args.out} (约 {stats['cjk_count']} 中文字, {len(stats['warnings'])} warnings)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
