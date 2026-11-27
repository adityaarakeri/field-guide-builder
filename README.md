# field-guide-builder

An AI agent skill that builds, refreshes, and schedules researched, shareable field guides answering one question:

> **"I have this machine. Which open-weight AI models fit, and how do I run them?"**

Each run produces:
- A **self-contained HTML page** (light/dark mode, mobile-first, zero external requests)
- A **Markdown copy** with YAML front matter and an embedded JSON model catalog
- A **`meta.json` state file** for deterministic refreshes across sessions
- An optional **hosted Artifact link** that stays at the same URL across updates

## Modes

- **Build**: Research current models for the target machine and generate a new guide.
- **Refresh**: Snapshot the previous guide into `history/<YYYY-MM-DD>/`, re-research, diff the JSON catalog by model `id`, and add a *"What changed since..."* summary.
- **Schedule**: Set up a recurring cron/daemon task that runs Refresh automatically.

## Companion Skills

`field-guide-builder` works best alongside these two separate skills:
- [handcraft-html](https://github.com/adityaarakeri/handcraft-html) — HTML layout, styling, and theme structure
- [humanize-content](https://github.com/adityaarakeri/humanize-content) — Natural, non-robotic writing rules

## Installation

Clone or copy this folder into your agent's skills directory (for example `.agents/skills/field-guide-builder` in a project, or `~/.gemini/config/skills/field-guide-builder` globally):

```bash
git clone https://github.com/adityaarakeri/field-guide-builder.git ~/.agents/skills/field-guide-builder
```

### Optional Tools

- **`pandoc`**: Used by `scripts/html_to_md.py` to convert the cleaned `<main>` HTML into GitHub-Flavored Markdown.
- **`playwright`** (`pip install playwright && playwright install chromium`): Used by `scripts/check_guide.py --playwright` to verify 360px mobile layout in light and dark mode.

## Example Prompts

- *"Build a field guide for an Apple Silicon Mac with 64 GB unified memory."*
- *"Build a local AI field guide for a PC with an RTX 5090 (32 GB VRAM) and 64 GB RAM, including uncensored models."*
- *"Refresh the `mac-64gb` field guide."*
- *"Schedule monthly updates for `mac-64gb` on the 1st at 9 AM."*

## Repository Structure

```text
field-guide-builder/
├── SKILL.md                      # Main skill instructions
├── README.md
├── references/
│   └── catalog-schema.md         # JSON schema for local-ai-field-guide/1 & meta.json
└── scripts/
    ├── verify_models.py          # Batch-verify Hugging Face repos & Ollama tags
    ├── html_to_md.py             # Convert HTML guide to Markdown + JSON catalog
    └── check_guide.py            # Em-dash, JSON schema, and Playwright layout checks
```
