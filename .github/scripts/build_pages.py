#!/usr/bin/env python3
"""Build the GitHub Pages site from README.md / README_EN.md.

The site is generated on every push to main by .github/workflows/pages.yml.
"""

from __future__ import annotations

import html
import shutil
from pathlib import Path

import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "_site"
REPO_URL = "https://github.com/jxiot/jd_xiot_ha"
BLOB_URL = f"{REPO_URL}/blob/main"
BRAND_ICON = ROOT / "custom_components/jd_xiot/brand/icon.png"

CSS = """
:root {
  color-scheme: light dark;
  --bg: #f6f7f9;
  --card: #ffffff;
  --text: #1a1d21;
  --muted: #5b6470;
  --border: #e3e6ea;
  --accent: #d81e06;
  --accent-soft: #fdeceb;
  --code-bg: #f3f4f6;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0f1216;
    --card: #161b22;
    --text: #e6e9ee;
    --muted: #9aa4b2;
    --border: #2a313a;
    --accent: #ff6b5e;
    --accent-soft: #2a1715;
    --code-bg: #1b2129;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
    "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  line-height: 1.7;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.topbar {
  position: sticky;
  top: 0;
  z-index: 10;
  background: color-mix(in srgb, var(--bg) 88%, transparent);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}
.topbar-inner {
  max-width: 960px;
  margin: 0 auto;
  padding: 12px 24px;
  display: flex;
  align-items: center;
  gap: 16px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 700;
  font-size: 17px;
  color: var(--text);
}
.brand:hover { text-decoration: none; }
.brand img { width: 28px; height: 28px; border-radius: 8px; }
.topbar nav { margin-left: auto; display: flex; gap: 18px; font-size: 14px; }
.topbar nav a { color: var(--muted); }
.topbar nav a:hover { color: var(--accent); text-decoration: none; }
.wrap { max-width: 960px; margin: 0 auto; padding: 0 24px; }
.hero { padding: 48px 0 8px; }
.hero h1 {
  margin: 0 0 12px;
  font-size: clamp(30px, 4.5vw, 44px);
  line-height: 1.2;
  letter-spacing: -0.02em;
}
.hero p { margin: 0 0 22px; color: var(--muted); font-size: 17px; max-width: 720px; }
.actions { display: flex; flex-wrap: wrap; gap: 10px; }
.btn {
  display: inline-block;
  padding: 9px 18px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--card);
  color: var(--text);
  font-size: 14px;
  font-weight: 600;
}
.btn:hover { text-decoration: none; border-color: var(--accent); color: var(--accent); }
.btn.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.btn.primary:hover { color: #fff; opacity: 0.9; }
.doc {
  margin: 28px 0 48px;
  padding: clamp(20px, 4vw, 44px);
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 16px;
}
.doc h2 {
  margin: 40px 0 12px;
  padding-top: 8px;
  font-size: 24px;
  border-top: 1px solid var(--border);
}
.doc h2:first-child { margin-top: 0; border-top: 0; }
.doc h3 { margin: 28px 0 8px; font-size: 18px; }
.doc p { margin: 10px 0; }
.doc ul, .doc ol { padding-left: 24px; }
.doc li { margin: 4px 0; }
.doc blockquote {
  margin: 16px 0;
  padding: 10px 16px;
  border-left: 3px solid var(--accent);
  background: var(--accent-soft);
  border-radius: 0 8px 8px 0;
  color: var(--muted);
}
.doc blockquote p { margin: 4px 0; }
.doc table { width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 14px; }
.doc th, .doc td { border: 1px solid var(--border); padding: 8px 12px; text-align: left; }
.doc th { background: var(--code-bg); }
.doc code {
  background: var(--code-bg);
  padding: 2px 6px;
  border-radius: 6px;
  font-size: 0.9em;
}
.doc pre {
  background: var(--code-bg);
  padding: 16px;
  border-radius: 10px;
  overflow-x: auto;
  border: 1px solid var(--border);
}
.doc pre code { background: none; padding: 0; }
footer {
  max-width: 960px;
  margin: 0 auto;
  padding: 0 24px 48px;
  color: var(--muted);
  font-size: 13px;
}
footer a { color: var(--muted); text-decoration: underline; }
@media (max-width: 640px) {
  .hero { padding-top: 32px; }
  .topbar nav { gap: 12px; }
}
"""

TEMPLATE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="icon" href="{icon}">
<style>{css}</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="{home}"><img src="{icon}" alt="JingDong Home">JingDong Home</a>
    <nav>
      <a href="{other_href}">{other_label}</a>
      <a href="{repo}">GitHub</a>
    </nav>
  </div>
</header>
<main class="wrap">
  <section class="hero">
    <h1>{heading}</h1>
    <p>{subtitle}</p>
    <div class="actions">{actions}</div>
  </section>
  <article class="doc">
{body}
  </article>
</main>
<footer>
  <a href="{repo}">GitHub</a> ·
  <a href="{repo}/releases">Releases</a> ·
  <a href="{repo}/issues">Issues</a> ·
  <a href="{repo}/blob/main/LICENSE">MIT License</a>
</footer>
</body>
</html>
"""

PAGES = [
    {
        "md": "README.md",
        "lang": "zh-CN",
        "out": OUT / "index.html",
        "title": "JingDong Home · Home Assistant 集成",
        "description": "通过局域网中控屏接入京东小家智能家居设备的 Home Assistant 自定义集成。",
        "heading": "JingDong Home",
        "subtitle": "通过局域网中控屏接入京东小家（JD Home）智能家居设备的 Home Assistant 自定义集成。安装、配置与设备支持一目了然。",
        "icon": "icon.png",
        "home": "./",
        "other_href": "en/",
        "other_label": "English",
        "actions": [
            ("安装", "#安装", "primary"),
            ("配置", "#配置", ""),
            ("支持的设备", "#支持的设备", ""),
            ("GitHub", REPO_URL, ""),
        ],
    },
    {
        "md": "README_EN.md",
        "lang": "en",
        "out": OUT / "en" / "index.html",
        "title": "JingDong Home · Home Assistant Integration",
        "description": "A custom Home Assistant integration for JingDong Home devices through the central control screen on your local network.",
        "heading": "JingDong Home",
        "subtitle": "A custom Home Assistant integration that connects JingDong Home smart-home devices through the central control screen on your local network.",
        "icon": "../icon.png",
        "home": "../",
        "other_href": "../",
        "other_label": "简体中文",
        "actions": [
            ("Install", "#installation", "primary"),
            ("Configuration", "#configuration", ""),
            ("Supported devices", "#supported-devices", ""),
            ("GitHub", REPO_URL, ""),
        ],
    },
]


def readme_body(path: Path) -> str:
    """Drop the language switcher and the first H1 from the README."""
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.startswith("# "):
            return "\n".join(lines[index + 1 :]).strip()
    return "\n".join(lines).strip()


def rewrite_links(body: str, lang: str) -> str:
    """Point README-internal links at their online location."""
    if lang == "zh-CN":
        body = body.replace('href="README_EN.md"', 'href="en/"')
        body = body.replace('href="README.md"', 'href="./"')
    else:
        body = body.replace('href="README.md"', 'href="../"')
        body = body.replace('href="README_EN.md"', 'href="./"')
    body = body.replace('href="TESTING.md"', f'href="{BLOB_URL}/TESTING.md"')
    body = body.replace('href="LICENSE"', f'href="{BLOB_URL}/LICENSE"')
    return body


def render(page: dict) -> str:
    source = ROOT / page["md"]
    body = markdown.markdown(
        readme_body(source),
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify_unicode}},
    )
    body = rewrite_links(body, page["lang"])
    actions = "".join(
        f'<a class="btn{" " + cls if cls else ""}" href="{href}">{html.escape(label)}</a>'
        for label, href, cls in page["actions"]
    )
    return TEMPLATE.format(
        lang=page["lang"],
        title=html.escape(page["title"]),
        description=html.escape(page["description"]),
        heading=html.escape(page["heading"]),
        subtitle=html.escape(page["subtitle"]),
        icon=page["icon"],
        home=page["home"],
        other_href=page["other_href"],
        other_label=page["other_label"],
        repo=REPO_URL,
        actions=actions,
        body=body,
        css=CSS,
    )


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    if BRAND_ICON.is_file():
        shutil.copyfile(BRAND_ICON, OUT / "icon.png")
    for page in PAGES:
        page["out"].parent.mkdir(parents=True, exist_ok=True)
        page["out"].write_text(render(page), encoding="utf-8")
        print(f"built {page['out'].relative_to(ROOT)}")


if __name__ == "__main__":
    main()
