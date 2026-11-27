# Catalog & State Schemas

## 1. Embedded Catalog (`local-ai-field-guide/1`)

Embed this JSON inside `<script type="application/json" id="model-catalog">...</script>` in the HTML file, and append it as a fenced `json` code block at the end of the Markdown copy.

When embedding inside HTML `<script>`, escape every `</` as `<\/` so `</script>` inside strings cannot prematurely close the script tag.

Keep each model's `id` stable across refreshes so changes can be diffed cleanly.

### Schema & Example

```json
{
  "schema": "local-ai-field-guide/1",
  "checked": "2026-11-27",
  "slug": "mac-64gb",
  "target_hardware": {
    "platform": "apple-silicon",
    "chip": "Apple M4 Max",
    "ram_gb": 64,
    "vram_gb": null,
    "effective_gpu_cap_gb": 48,
    "comfortable_weights_gb": 40
  },
  "fit_rules": [
    "GB ≈ params(B) * bits / 8 * 1.1",
    "MoE models require memory for total params_b, not just active_b.",
    "Context overhead adds 2 to 8 GB for 32K to 128K tokens (roughly halved with 8-bit KV cache).",
    "Mac default GPU cap is ~75% of RAM (raisable via sudo sysctl iogpu.wired_limit_mb=<MB>, leaving >= 8 GB for macOS).",
    "Only one heavyweight model fits in memory at a time."
  ],
  "changes": [
    {
      "type": "added",
      "id": "qwen3-coder-30b-a3b",
      "summary": "Added as top lean coding pick (18 GB at 4-bit, fast MoE)."
    }
  ],
  "models": [
    {
      "id": "qwen3-coder-30b-a3b",
      "name": "Qwen3 Coder 30B A3B",
      "use": ["coding"],
      "arch": "moe",
      "params_b": 30.5,
      "active_b": 3.3,
      "context": 131072,
      "license": "Apache-2.0",
      "builds": [
        {
          "runtime": "ollama",
          "tag": "qwen3-coder:30b",
          "quant": "Q4_K_M",
          "bits": 4,
          "gb": 18.6,
          "verified": true
        },
        {
          "runtime": "mlx-lm",
          "repo": "mlx-community/Qwen3-Coder-30B-A3B-Instruct-4bit",
          "quant": "4bit",
          "bits": 4,
          "gb": 17.2,
          "verified": true
        }
      ]
    }
  ]
}
```

### Field Notes

- `schema`: Must be `"local-ai-field-guide/1"`.
- `checked`: ISO date `YYYY-MM-DD`.
- `changes`: Required in Refresh mode (array of `{type, id, summary}` where `type` is `"added" | "removed" | "changed" | "top_pick"`); omit or use `[]` on initial Build.
- `models[].id`: Lowercase, hyphenated, stable across refreshes.
- `models[].use`: Array of use-case slugs (e.g., `coding`, `chat`, `vision`, `image`, `video`, `voice`, `music`, `uncensored`).
- `models[].arch`: `"dense"` or `"moe"`.
- `models[].builds[]`: Each build must include `runtime`, either `repo` or `tag`, at least one of `bits` or `quant`, `gb` (number), and `verified` (boolean). Set `"verified": false` if you could not confirm the repo/tag live.

---

## 2. State File (`meta.json`)

Save `<output folder>/ai-field-guides/<slug>/meta.json` alongside the HTML and Markdown files so Refresh and Schedule modes work reliably across sessions without relying on implicit agent memory.

```json
{
  "slug": "mac-64gb",
  "hardware": "Apple Silicon Mac, 64 GB unified memory",
  "use_cases": ["coding", "chat", "vision", "image", "video", "voice", "music"],
  "uncensored": false,
  "last_checked": "2026-11-27",
  "html_path": "./ai-field-guides/mac-64gb/index.html",
  "markdown_path": "./ai-field-guides/mac-64gb/guide.md",
  "artifact_url": "https://example.com/artifacts/...",
  "schedule": "0 9 1 * * (America/Los_Angeles)"
}
```
