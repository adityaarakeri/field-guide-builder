#!/usr/bin/env python3
"""Validate generated field-guide HTML and Markdown before delivery.

Checks:
1. Zero em-dashes ("—") in HTML and Markdown.
2. <script type="application/json" id="model-catalog"> parses cleanly and
   includes required local-ai-field-guide/1 fields.
3. Optional Playwright check at 360px width in light and dark mode
   (scrollWidth == 360, zero page errors, optional screenshots).

Usage:
  python3 scripts/check_guide.py --html index.html --md guide.md
  python3 scripts/check_guide.py --html index.html --md guide.md --playwright --screenshots-dir ./tmp-shots
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path


REQUIRED_TOP_KEYS = {"schema", "checked", "target_hardware", "fit_rules", "models"}


def check_em_dash(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    count = text.count("—")
    if count:
        return [f"{path}: found {count} em-dash(es) ('—')"]
    return []


def check_catalog(html_path: str) -> list[str]:
    errors: list[str] = []
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    match = re.search(
        r'<script[^>]*type=["\']application/json["\'][^>]*id=["\']model-catalog["\'][^>]*>(.*?)</script>',
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if not match:
        return [f"{html_path}: missing <script type=\"application/json\" id=\"model-catalog\">"]

    raw = match.group(1).replace("<\\/", "</").strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as err:
        return [f"{html_path}: invalid catalog JSON: {err}"]

    if data.get("schema") != "local-ai-field-guide/1":
        errors.append(f"{html_path}: schema must be 'local-ai-field-guide/1', got {data.get('schema')!r}")

    missing = REQUIRED_TOP_KEYS - set(data.keys())
    if missing:
        errors.append(f"{html_path}: catalog missing keys: {sorted(missing)}")

    for idx, model in enumerate(data.get("models", [])):
        if not model.get("id"):
            errors.append(f"{html_path}: models[{idx}] missing 'id'")
        for b_idx, build in enumerate(model.get("builds", [])):
            if "verified" not in build:
                errors.append(f"{html_path}: models[{idx}].builds[{b_idx}] missing 'verified'")

    return errors


def check_playwright(html_path: str, screenshots_dir: str | None) -> list[str]:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return ["playwright not installed; skipping browser layout check (install playwright to enable)."]

    errors: list[str] = []
    file_url = Path(html_path).resolve().as_uri()
    if screenshots_dir:
        os.makedirs(screenshots_dir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for scheme in ("light", "dark"):
            page = browser.new_page(viewport={"width": 360, "height": 800}, color_scheme=scheme)
            page_errors: list[str] = []
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.goto(file_url, wait_until="load")

            scroll_w = page.evaluate("document.documentElement.scrollWidth")
            if scroll_w != 360:
                errors.append(f"{scheme} mode: scrollWidth is {scroll_w}, expected 360")
            if page_errors:
                errors.append(f"{scheme} mode page errors: {page_errors}")

            if screenshots_dir and scheme == "light":
                page.screenshot(path=os.path.join(screenshots_dir, "hero-light.png"))
                agents = page.locator("text=For AI agents").first
                if agents.count() > 0:
                    agents.scroll_into_view_if_needed()
                    page.screenshot(path=os.path.join(screenshots_dir, "agents-light.png"))
            page.close()
        browser.close()

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate field-guide HTML and Markdown.")
    parser.add_argument("--html", required=True, help="HTML file path")
    parser.add_argument("--md", required=True, help="Markdown file path")
    parser.add_argument("--playwright", action="store_true", help="Run 360px Playwright check")
    parser.add_argument("--screenshots-dir", help="Optional directory to save screenshots")
    args = parser.parse_args()

    errors: list[str] = []
    errors.extend(check_em_dash(args.html))
    errors.extend(check_em_dash(args.md))
    errors.extend(check_catalog(args.html))

    if args.playwright:
        pw_notes = check_playwright(args.html, args.screenshots_dir)
        for note in pw_notes:
            if "skipping browser layout check" in note:
                print(f"WARN: {note}")
            else:
                errors.append(note)

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    print("PASS: all checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
