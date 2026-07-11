---
name: liminal-orchestrator
description: "Orchestrate the Liminal multi-agent writing team (Opus/Haiku/Fable/Fugue/Citadel) from sakura profile. When boss says '讓liminal寫'、'liminal plan'、'派haiku'、'潤稿' for the novel project, load this skill."
tags: [liminal, writing, delegation, multi-agent, novel]
triggers:
  - "liminal"
  - "讓liminal"
  - "派opus"
  - "派haiku"
  - "派fable"
  - "派fugue"
  - "派citadel"
  - "寫章節"
  - "潤稿"
  - "大綱"
  - "初稿"
---

# Liminal Orchestrator

Orchestrate the **Liminal** multi-agent writing team from the sakura profile. Liminal is a 5-worker novel-writing pipeline with Obsidian-style knowledge management.

## Profile & Model

- **Profile**: `liminal` — pass `profile="liminal"` on all delegate_task calls
- **Model override (mandatory)**: `model={"provider": "opencode-go", "model": "qwen3.7-plus"}` — without this, children inherit the parent model (mimo), which is wrong for writing tasks
- **Max concurrent children**: 3 (`max_spawn_depth=2`)

## Decision Tree

```
Boss says something about writing
  │
  ├─ "plan chapter" / "大綱" / "規劃"
  │   → Opus (outline)
  │
  ├─ "寫初稿" / "動筆" / "haiku write"
  │   → Haiku (draft) — requires outline to exist
  │
  ├─ "人性化" / "fable" / "去AI"
  │   → Fable (humanize) — requires draft to exist
  │
  ├─ "潤稿" / "copyedit" / "fugue"
  │   → Fugue (copyedit) — requires humanized draft to exist
  │
  ├─ "KB" / "角色檔案" / "世界觀"
  │   → Citadel (KB architect) — parallel, triggered by any stage output
  │
  └─ Full pipeline (new chapter from scratch)
      1. Opus → outline
      2. Haiku → draft (wait for Opus)
      3. Fable → humanize (wait for Haiku)
      4. Fugue → copyedit (wait for Fable)
      (* Citadel runs in parallel with all stages)
```

## Worker Skills (Absolute Paths)

| Worker | Skill Path |
|--------|-----------|
| Opus | `/Users/dorayaki/.hermes/profiles/liminal/skills/opus-novel-planner/SKILL.md` |
| Haiku | `/Users/dorayaki/.hermes/profiles/liminal/skills/haiku-senior-writer/SKILL.md` |
| Fable | `/Users/dorayaki/.hermes/profiles/liminal/skills/fable-humanizer/SKILL.md` |
| Fugue | `/Users/dorayaki/.hermes/profiles/liminal/skills/fugue-copyeditor/SKILL.md` |
| Citadel | `/Users/dorayaki/.hermes/profiles/liminal/skills/citadel-kb-architect/SKILL.md` |

**Always read the target worker's SKILL.md before delegating.** Include its content in the goal or context.

## Delegate Template

```python
delegate_task(
  goal="你是 [Worker名]，[role]。[skill content摘要] + [具體任務]",
  toolsets=["file", "terminal"],
  profile="liminal",
  model={"provider": "opencode-go", "model": "qwen3.7-plus"}
)
```

## Project Root

`/Users/dorayaki/Desktop/kyudo` — Obsidian vault for the novel project (macOS path).

## Current Novel: 弓道女學霸

- **Files location**: `/Users/dorayaki/Desktop/kyudo/`
  - `01_DevOps/01a_Overview/ProjectState.md` — project state
  - `02_Outlines/Ch{N}_outline.md` — chapter outlines
  - `03_Drafts/Ch{N}_draft.md` — chapter drafts
  - `04_Copyedits/Ch{N}_copyedited.md` — copyedited chapters
  - `11_Characters/{Name}.md` — character files
- **Progress**: Ch1 ✅ Ch2 ✅ Ch3 ✅ (draft + copyedited for Ch1-2, outline + draft for Ch3)
- **Structure target**: 8 chapters total

## Report Format

After each delegation, report back to boss:

```
✅ 完成：[one-line summary]
📄 成品：[file path]
⚠️ 待確認：[if any]
```

## Pitfalls

1. **Always specify model** — omitting it causes children to use mimo instead of qwen3.7-plus
2. **Use absolute paths** — `~` gets sandboxed to the wrong directory in liminal profile
3. **Read SKILL.md before delegate** — workers need their role instructions injected into goal/context
4. **Sequential dependency** — Haiku needs Opus, Fable needs Haiku, Fugue needs Fable
5. **Citadel is parallel** — not a sequential stage, triggered by any worker's output
6. **File delivery on Telegram** — MEDIA: syntax only works for images/audio/video, not .md files. See memory note for Telegram file delivery workaround.
