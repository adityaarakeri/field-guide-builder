#!/usr/bin/env python3
"""Verify Hugging Face model repos and Ollama tags before publishing.

Usage:
  python3 scripts/verify_models.py --hf mlx-community/Qwen2.5-Coder-32B-Instruct-4bit --ollama qwen3.6:35b
  python3 scripts/verify_models.py --catalog path/to/catalog.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from typing import Any


USER_AGENT = "field-guide-builder/1.0"


def fetch_json(url: str, timeout: int = 15) -> tuple[int, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, None
    except Exception as err:  # noqa: BLE001
        return 0, str(err)


def fetch_text(url: str, timeout: int = 15) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as err:
        return err.code, ""
    except Exception as err:  # noqa: BLE001
        return 0, str(err)


def verify_hf(repo: str) -> dict[str, Any]:
    url = f"https://huggingface.co/api/models/{repo}"
    status, data = fetch_json(url)
    if status == 200 and isinstance(data, dict):
        used_bytes = data.get("usedStorage")
        gb = round(used_bytes / (1024**3), 2) if isinstance(used_bytes, (int, float)) else None
        return {
            "type": "hf",
            "id": repo,
            "verified": True,
            "status": status,
            "used_storage_gb": gb,
            "gated": bool(data.get("gated", False)),
            "url": f"https://huggingface.co/{repo}",
        }
    return {
        "type": "hf",
        "id": repo,
        "verified": False,
        "status": status,
        "error": data if isinstance(data, str) else f"HTTP {status}",
        "url": f"https://huggingface.co/{repo}",
    }


def verify_ollama(tag: str) -> dict[str, Any]:
    name, _, variant = tag.partition(":")
    if "/" in name:
        page_url = f"https://ollama.com/{name}"
        tags_url = f"https://ollama.com/{name}/tags"
    else:
        page_url = f"https://ollama.com/library/{name}"
        tags_url = f"https://ollama.com/library/{name}/tags"

    status, html = fetch_text(tags_url)
    if status != 200:
        status, html = fetch_text(page_url)

    if status != 200:
        return {
            "type": "ollama",
            "id": tag,
            "verified": False,
            "status": status,
            "error": f"HTTP {status}",
            "url": page_url,
        }

    if variant:
        pattern = re.compile(rf"\b{re.escape(name)}:{re.escape(variant)}\b")
        tag_found = bool(pattern.search(html)) or f":{variant}" in html
    else:
        tag_found = True

    return {
        "type": "ollama",
        "id": tag,
        "verified": tag_found,
        "status": status,
        "url": tags_url,
        "note": None if tag_found else f"Model page exists, but tag ':{variant}' was not matched.",
    }


def load_from_catalog(path: str) -> tuple[list[str], list[str]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    hf_repos: list[str] = []
    ollama_tags: list[str] = []
    for model in data.get("models", []):
        for build in model.get("builds", []):
            if build.get("repo"):
                hf_repos.append(build["repo"])
            if build.get("tag") and build.get("runtime") == "ollama":
                ollama_tags.append(build["tag"])
    return sorted(set(hf_repos)), sorted(set(ollama_tags))


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify HF repos and Ollama tags.")
    parser.add_argument("--hf", action="append", default=[], help="Hugging Face repo (owner/name)")
    parser.add_argument("--ollama", action="append", default=[], help="Ollama tag (model:tag)")
    parser.add_argument("--catalog", help="Path to a model-catalog JSON file")
    args = parser.parse_args()

    hf_repos = list(args.hf)
    ollama_tags = list(args.ollama)
    if args.catalog:
        cat_hf, cat_ol = load_from_catalog(args.catalog)
        hf_repos.extend(cat_hf)
        ollama_tags.extend(cat_ol)

    if not hf_repos and not ollama_tags:
        parser.error("Provide at least one --hf, --ollama, or --catalog.")

    results = [verify_hf(r) for r in dict.fromkeys(hf_repos)]
    results.extend(verify_ollama(t) for t in dict.fromkeys(ollama_tags))
    print(json.dumps(results, indent=2))

    return 0 if all(r["verified"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
