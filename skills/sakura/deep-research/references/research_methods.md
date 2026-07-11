# Self-Research Fallback Techniques

When delegation fails and the main agent must conduct research directly.

## Tool Selection for Self-Research

| Data Source | Best Tool | Why |
|-------------|-----------|-----|
| Official docs (text-heavy pages) | `web_extract` | Fast, clean markdown, no browser overhead |
| Dynamic/JS-rendered pages | `browser_console(document.querySelector('.markdown').innerText.substring(...))` | Extracts rendered text from SPAs |
| Multiple pages in parallel | `web_extract(urls=[...])` | Up to 5 URLs per call |
| Search + extract combo | `web_search` → `web_extract` | Search for URLs, then extract |
| GitHub Issues / Discussions | `web_extract` on issue URL | Returns full issue body + comments |

## Docusaurus Sites (like Hermes docs)

Docusaurus renders client-side. `web_extract` sometimes returns empty content.

Fallback chain:
1. `web_extract` — try first, works ~70% of the time
2. `browser_navigate` + `browser_console(document.querySelector('.markdown').innerText)` — reliable fallback
3. For truncated content: `browser_console(expression="document.querySelector('.markdown').innerText.substring(START, END)")` with increasing offsets

## Report Structure (Simplified for Self-Research)

When doing research without subagents, simplify the report structure:
- Still produce HTML report with tables
- Still include source citations (minimum 3)
- Skip `validate.py` / `fact_checker` scripts (require uv + project deps)
- Use manual cross-referencing: verify key claims against 2+ sources
- Include "limitations" section noting reduced verification depth

## Research Batching

For N platforms/topics being compared:
1. Batch all `web_extract` calls (up to 5 URLs)
2. Batch all `web_search` calls
3. Write report after all data collected — don't interleave research and writing
