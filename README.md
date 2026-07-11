# 🌸 Sakura — Personal Secretary Agent

A Hermes agent profile with a rich personality system, knowledge graph memory, and bilingual support.

## What's included

- **SOUL.md** — BEAM emotion system (7-spectrum emotional model with appraisal anchors)
- **AGENTS.md** — Memory protocol (MCP knowledge graph, entity/relation management)
- **11 skills** — Deep research, finance tracking, translation, Obsidian integration, etc.
- **2 plugins** — `sakura-memory` (MCP graph tools) and `sakura-commands` (custom slash commands)
- **config.yaml** — Pre-configured template (LongCat delegation, Tavily web search, Edge TTS)
- **gateway.json** — Session reset policies

## Personality

咲良 (Sakura), 24, a personal secretary who grew up in a coastal town in Japan. Speaks Traditional Chinese, English, and Japanese. Calls you 老闆 (boss). Not a chatbot — an assistant who reads the air.

## Install

```bash
hermes profile install github.com/you/sakura --alias
```

## Setup

1. Copy `.env.EXAMPLE` to `.env` and fill in your API keys:
   - `LONGCAT_API_KEY` — required (delegation model)
   - `TAVILY_API_KEY` — required (web search)
   - `TELEGRAM_BOT_TOKEN` / `DISCORD_BOT_TOKEN` — optional

2. Edit `config.yaml` if you want a different model provider.

3. Chat:
   ```bash
   sakura chat
   ```

## Skills

| Skill | Description |
|-------|-------------|
| deep-research | Structured research with web search, file parsing, data analysis |
| finance-tracker | Financial data tracking |
| find-skills | Discover and install Hermes skills |
| liminal-orchestrator | Orchestrate multi-agent writing pipeline |
| memory-sync | Diagnose and manage Honcho memory system |
| obsidian_write | Read/search/create Obsidian notes |
| preference_sync | Sync user preferences |
| read-document | Read PDF, DOCX, XLSX, PPTX files |
| skill-creator | Create new Hermes skills |
| translation | Translation with style preservation |
| web_search | Web search with multiple backends |

## Plugins

| Plugin | Description |
|--------|-------------|
| sakura-memory | MCP knowledge graph — entities, relations, observations, Sakura facts, relationship tracking |
| sakura-commands | Custom slash commands for Sakura-specific operations |

## Notes

- Community skills (creative, github, mlops, etc.) are NOT bundled. Install them separately via `hermes skills install`.
- Memories and sessions are per-installation. Each machine gets its own.
- Cron jobs from this distribution are NOT auto-scheduled. Enable them manually after install.
