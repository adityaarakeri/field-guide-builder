#!/usr/bin/env python3
"""Convert a field-guide HTML file into its companion Markdown file.

Extracts <main>, strips fit meters, replaces the memory bar with a one-line
text summary, converts callout labels to bold text, runs pandoc to GFM,
prepends YAML front matter, and appends the model-catalog JSON block.

Usage:
  python3 scripts/html_to_md.py --html index.html --out guide.md --slug mac-64gb
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys


def extract_main(html: str) -> str:
    match = re.search(r"<main\b[^>]*>(.*?)</main>", html, flags=re.DOTALL | re.IGNORECASE)
    if not match:
        raise ValueError("Could not find <main>...</main> in HTML.")
    return match.group(1)


def extract_title(html: str) -> str:
    match = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, flags=re.DOTALL | re.IGNORECASE)
    if match:
        return re.sub(r"<[^>]+>", "", match.group(1)).strip()
    match = re.search(r"<title\b[^>]*>(.*?)</title>", html, flags=re.DOTALL | re.IGNORECASE)
    if match:
        return re.sub(r"<[^>]+>", "", match.group(1)).strip()
    return "Local AI Field Guide"


def extract_catalog(html: str) -> dict:
    match = re.search(
        r'<script[^>]*id=["\']model-catalog["\'][^>]*>(.*?)</script>',
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if not match:
        raise ValueError('Could not find <script id="model-catalog"> in HTML.')
    raw = match.group(1).replace("<\\/", "</").strip()
    return json.loads(raw)


def clean_main_html(main_html: str) -> str:
    # Strip fit meter elements (common class names: fit-meter, meter, progress)
    cleaned = re.sub(
        r'<div[^>]*class=["\'][^"\']*\bfit-meter\b[^"\']*["\'][^>]*>.*?</div>',
        "",
        main_html,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # Replace visual memory bar with a one-line summary if data-summary is present, else remove bar divs
    def _replace_mem_bar(m: re.Match[str]) -> str:
        tag = m.group(0)
        summary = re.search(r'data-summary=["\']([^"\']+)["\']', tag)
        if summary:
            return f"<p><strong>Memory budget:</strong> {summary.group(1)}</p>"
        return ""

    cleaned = re.sub(
        r'<div[^>]*class=["\'][^"\']*\bmemory-bar\b[^"\']*["\'][^>]*>.*?</div>',
        _replace_mem_bar,
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # Turn callout labels into bold text
    cleaned = re.sub(
        r'<(span|div|p)[^>]*class=["\'][^"\']*\bcallout-label\b[^"\']*["\'][^>]*>(.*?)</\1>',
        r"<p><strong>\2</strong></p>",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return cleaned


def run_pandoc(fragment_html: str) -> str:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise RuntimeError("pandoc is not installed. Install pandoc to generate GFM Markdown.")
    proc = subprocess.run(
        [pandoc, "-f", "html", "-t", "gfm-raw_html", "--wrap=none"],
        input=fragment_html,
        text=True,
        capture_output=True,
        check=True,
    )
    return proc.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert field-guide HTML to Markdown.")
    parser.add_argument("--html", required=True, help="Input HTML path")
    parser.add_argument("--out", required=True, help="Output Markdown path")
    parser.add_argument("--slug", help="Override slug from catalog")
    args = parser.parse_args()

    with open(args.html, "r", encoding="utf-8") as f:
        html = f.read()

    catalog = extract_catalog(html)
    title = extract_title(html)
    checked = catalog.get("checked", "")
    slug = args.slug or catalog.get("slug", "")

    main_html = clean_main_html(extract_main(html))
    body_md = run_pandoc(main_html)

    front_matter = (
        f"---\n"
        f"title: {json.dumps(title)}\n"
        f"checked: {json.dumps(checked)}\n"
        f"slug: {json.dumps(slug)}\n"
        f"---\n\n"
    )
    catalog_block = f"\n\n## Model Catalog (JSON)\n\n```json\n{json.dumps(catalog, indent=2)}\n```\n"

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(front_matter + body_md + catalog_block)

    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
