---
name: "field-guide-builder"
description: >-
  Build, refresh, or schedule a researched, shareable field guide (HTML, Markdown,
  and optional hosted link) on which open-weight AI models fit a given machine and
  how to run them. Use when the user asks which local AI models fit their Mac or
  GPU, or asks to refresh or schedule an existing hardware field guide.
---

# Field guide builder

This skill makes a field guide answering one question: "I have this machine. Which open-weight AI models fit, and how do I run them?" The guide works for people and for AI agents. Each run delivers a self-contained HTML page, a Markdown copy, a `meta.json` state file, and (when a hosted Artifact tool is available) a hosted link that stays the same across refreshes. The guide can also be kept up to date on a schedule, with a "what changed" section on every refresh.

## Companion skills

Load these separate skills when available:
- [handcraft-html](https://github.com/adityaarakeri/handcraft-html) for HTML layout, styling, and theme structure.
- [humanize-content](https://github.com/adityaarakeri/humanize-content) for natural, non-robotic prose.

## Modes

Work out which mode applies from the request:
- **Build**: there's no guide yet for this hardware.
- **Refresh**: a guide already exists (check `<output folder>/ai-field-guides/<slug>/meta.json` and existing files). Update it and add a changelog.
- **Schedule**: the user wants refreshes to happen on their own. Set up a recurring task that runs Refresh.

## 1. Pin down the inputs

Take these from the request. For anything missing, use the default and say which default you used.

- **Hardware**: chip family and memory. Default: Apple Silicon Mac, 64 GB unified memory. Also handle single-GPU NVIDIA PCs, where you budget VRAM and system RAM separately. (For multi-GPU or AMD/ROCm, ask or adapt the fit rules explicitly.)
- **Use cases**: default is coding, general chat, vision, image and video, voice (TTS, STT, cloning), music.
- **Uncensored section**: include it only if asked, and always with a short responsible-use note.
- **Audience**: write for a general reader. Don't address one specific person (no "he" or "your friend").
- **Slug & output folder**: e.g. `mac-64gb` or `rtx5090-pc`. Default `<output folder>` is the current workspace root (`./ai-field-guides/<slug>/`).

## 2. Research fresh, never from memory

The landscape changes monthly. Run searches in parallel, one per requested use case. Examples: `"best local coding model <RAM>GB <platform> <month year>"`, `"open weight video generation <platform> <year>"`, `"open source TTS voice cloning <MLX or CUDA> <year>"`, `"open music generation local <year>"`, `"local image generation <platform> <year>"` (and `"abliterated uncensored local LLM <year>"` only if the uncensored section was requested).

Read the top pages using your web/research tool or `curl`. For each model, collect total and active params, quant sizes in GB, context length, licence, runtime, and any measured speed on similar hardware. Note each page's date, and flag claims that conflict between pages (for example fake "new version" weights).

## 3. Verify every identifier

Agents paste identifiers literally. Before publishing, confirm each Hugging Face repo via `https://huggingface.co/api/models/<repo>` (status plus `usedStorage`) and each Ollama tag via `https://ollama.com/library/<name>` or `https://ollama.com/<user>/<name>`. You can batch-check them with [verify_models.py](./scripts/verify_models.py):

```bash
python3 scripts/verify_models.py --hf owner/repo --ollama model:tag
```

Fix wrong tags (a common one: Ollama drops the `"-a3b"` suffix, e.g. `qwen3.6:35b`). Mark anything you could not verify as approximate, and set `"verified": false` for it in the catalog.

## 4. Compute the fit rules for this machine

- Size estimate: `GB ≈ params(B) × bits ÷ 8 × 1.1`.
- MoE models: compute memory footprint from **total** `params_b`, not `active_b`.
- Context overhead: 2 to 8 GB for 32K to 128K tokens, roughly halved with an 8-bit KV cache.
- Mac: the default GPU cap is about 75% of RAM. It can be raised with `sudo sysctl iogpu.wired_limit_mb=<MB>`, leaving at least 8 GB for macOS. Comfortable weights are about `RAM × 0.62`.
- PC: weights should fit in VRAM. Partial offload to system RAM works but is much slower. Say so.
- Only one heavyweight model fits at a time. Say so explicitly.

## 5. Page structure

Load the `handcraft-html` skill. Default to the Anthropic theme, with light and dark mode, mobile first, inline CSS and JS, and no external requests. Sections, in order:

1. Short version: a single "if you only read one box" recommendation, plus a "checked `<YYYY-MM-DD>`" kicker.
2. **What changed since last time.** Refresh mode only; goes right under the short version (see Step 8).
3. Key concepts, each with a plain-language analogy: unified memory or VRAM, quantization, MoE (the "A3B" naming), context and the KV cache, MLX vs GGUF.
4. Memory budget, shown as a visual bar (add `class="memory-bar"` and a `data-summary="..."` attribute so the Markdown converter can replace it cleanly).
5. One section per use case. Each model gets a card with a tag, a description, a spec line (params, size, exact tag or repo), and a fit meter (`class="fit-meter"`) against total memory.
6. Licence warnings for video and image models.
7. Uncensored models (if included): what abliteration and Heretic are, the picks, and a responsible-use and quirks callout.
8. Lightweight setups. State plainly that on a Mac, VRAM is the shared RAM. Cover five levers (4-bit, MoE, smaller context, KV cache quantization, unloading), the matching Ollama, `llama.cpp`, and `mlx-lm` flags, a lean pick per job, and side-by-side combos.
9. Runtimes: LM Studio, Ollama, `mlx-lm`, `llama.cpp` (`vLLM` for NVIDIA), with copy-paste commands. Then Open WebUI and other front ends.
10. Coding agent hookups: Continue, Aider, OpenCode, Cline, Zed, Claude Code via LM Studio.
11. One big model at a time, memory tuning, and disk space (where each tool stores models, external SSD env vars).
12. A day-one setup checklist.
13. A "For AI agents" section: the date checked, that `"verified"` means confirmed to exist, what to ask before doing (`sudo`, downloads over 20 GB, deletions, gated repos, uncensored installs), how to check memory first (`sysctl hw.memsize` or `nvidia-smi`, `ollama ps`), and the numbered fit rules.
14. Sources, with links and the dates they were read.

Embed `<script type="application/json" id="model-catalog">` using the `local-ai-field-guide/1` schema in [catalog-schema.md](./references/catalog-schema.md). Escape every `</` as `<\/` inside the JSON block so `</script>` cannot close the tag early. Add `<link rel="alternate" type="text/markdown">` pointing at the Markdown copy. Keep model `id`s stable between refreshes so changes can be diffed.

## 6. Writing rules

- Make it sound human: vary sentence length, be specific, and use no zombie words (seamless, robust, leverage, cutting-edge). Apply the `humanize-content` skill if it's available.
- Never use em-dashes (`—`). Use commas, periods, colons, or parentheses instead.
- Explain every new concept with a concrete analogy.
- Be honest about uncertainty: sizes come from download pages and speeds from community reports.

## 7. Markdown copy

Run [html_to_md.py](./scripts/html_to_md.py) (requires `pandoc`):

```bash
python3 scripts/html_to_md.py --html <html_path> --out <md_path> --slug <slug>
```

This extracts `<main>`, strips `.fit-meter` elements, replaces `.memory-bar` with its `data-summary`, turns `.callout-label` into bold text, converts to GFM via `pandoc -f html -t gfm-raw_html --wrap=none`, prepends front matter (`title`, `checked`, `slug`), and appends the JSON catalog in a fenced block.

## 8. Refresh mode: the changelog

1. Before overwriting anything, copy the current HTML and Markdown into `history/<YYYY-MM-DD>/` (using the previous `checked` date) in the same folder.
2. Load the old catalog JSON from the old HTML (and `meta.json` if present). After new research, diff it against the new catalog by `id`:
   - **Added**: new models worth knowing about, with a one-line reason.
   - **Removed or replaced**: what dropped out and what replaced it.
   - **Changed**: size changes of 10% or more, new quants or tags, licence changes, tags that no longer exist.
   - **Top-pick changes**: any change to the "short version" recommendation.
3. Render this as a short "What changed since `<old date>`" callout of at most about 8 bullets, written in plain language. If nothing meaningful changed, say that in one line and still bump the checked date.
4. Put the same diff in the catalog's `changes` field.

## 9. Check before delivering

Run [check_guide.py](./scripts/check_guide.py):

```bash
python3 scripts/check_guide.py --html <html_path> --md <md_path> --playwright --screenshots-dir /tmp/fgb-shots
```

It verifies:
- Zero em-dashes (`—`) in both files.
- `<script type="application/json" id="model-catalog">` parses and matches `local-ai-field-guide/1`.
- If Playwright is installed: 360 px wide in light and dark mode has `scrollWidth === 360` and zero page errors. Inspect the hero, card, and agents screenshots.

## 10. Publish the hosted link (when available)

If your environment provides a hosted Artifact publish tool, publish the HTML so there's one link to share that always shows the latest version:

- First build: publish with a short title (e.g. `"Local AI on a 64 GB Mac"`) and a one-sentence description. Save the returned URL in `meta.json` under `artifact_url`.
- Refresh: read `artifact_url` from `meta.json` and publish to that same URL so the link stays the same.
- The artifact viewer may block browser storage, so wrap theme-toggle `localStorage` access in `try/catch`.

If no hosted Artifact tool is available, skip publishing and deliver the local HTML and Markdown paths.

## 11. Schedule mode

When the user asks for automatic updates, create a persistent recurring task (e.g., `IsDaemon: true` in `schedule`, default monthly on the 1st at 9 AM in the user's time zone) whose prompt is:

> Use the `field-guide-builder` skill in Refresh mode for slug `<slug>` (hardware: `<hardware>`, use cases: `<list>`, uncensored: `<yes/no>`). Update `meta.json`, publish to the saved `artifact_url` if available, and post a short summary of what changed.

Confirm the schedule with the user in their time zone, and save it to `meta.json`.

## 12. Deliver

Write or update `<output folder>/ai-field-guides/<slug>/meta.json` (see [catalog-schema.md](./references/catalog-schema.md)). Deliver the HTML and Markdown files and the hosted link (if published). Summarize the top pick per use case in four or five bullets. In Refresh mode, lead with the two or three biggest changes.
