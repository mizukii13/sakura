"""Sakura Memory plugin - knowledge graph tools for Sakura profile."""

from __future__ import annotations

import json
import logging
from typing import Any

from .memory_graph import (
    ENTITY_SCHEMA,
    RELATION_SCHEMA,
    add_observations,
    create_entities,
    create_relations,
    delete_entities,
    delete_observations,
    read_graph,
    sakura_get_facts,
    sakura_get_relationship,
    sakura_set_fact,
    sakura_set_relationship,
    search_nodes,
)

logger = logging.getLogger(__name__)


def _json(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False, default=str)


def _tool_create_entities(args: dict, **kwargs) -> str:
    entities = args.get("entities") or []
    return _json(create_entities(entities))


def _tool_read_graph(args: dict, **kwargs) -> str:
    return _json(read_graph())


def _tool_search_nodes(args: dict, **kwargs) -> str:
    query = args.get("query", "")
    return _json(search_nodes(query))


def _tool_add_observations(args: dict, **kwargs) -> str:
    entity_ref = args.get("entity") or ""
    observations = args.get("observations") or []
    if isinstance(observations, str):
        observations = [observations]
    return _json(add_observations(entity_ref, observations))


def _tool_create_relations(args: dict, **kwargs) -> str:
    relations = args.get("relations") or []
    return _json(create_relations(relations))


def _tool_delete_observations(args: dict, **kwargs) -> str:
    entity_ref = args.get("entity") or ""
    keys = args.get("keys") or []
    return _json(delete_observations(entity_ref, keys))


def _tool_delete_entities(args: dict, **kwargs) -> str:
    refs = args.get("entities") or []
    return _json(delete_entities(refs))


def _tool_sakura_get_facts(args: dict, **kwargs) -> str:
    return _json(sakura_get_facts())


def _tool_sakura_set_fact(args: dict, **kwargs) -> str:
    item = args.get("item") or ""
    value = args.get("value") or ""
    trigger = args.get("trigger")
    return _json(sakura_set_fact(item, value, trigger))


def _tool_sakura_get_relationship(args: dict, **kwargs) -> str:
    return _json(sakura_get_relationship())


def _tool_sakura_set_relationship(args: dict, **kwargs) -> str:
    temperature = args.get("temperature") or ""
    note = args.get("note")
    return _json(sakura_set_relationship(temperature, note))


def _slash_schema(args: str):
    lines = [
        "**Sakura Memory - entity & relation types**",
        "",
        "| entityType | Use for |",
        "|-----------|---------|",
    ]
    for k, v in ENTITY_SCHEMA.items():
        lines.append(f"| `{k}` | {v} |")
    lines.extend(["", "| relationType | Meaning |", "|--------------|---------|"])
    for k, v in RELATION_SCHEMA.items():
        lines.append(f"| `{k}` | {v} |")
    return "\n".join(lines)


def _slash_graph(args: str):
    return _json(read_graph())


def _slash_facts(args: str):
    return _json(sakura_get_facts())


def _slash_relationship(args: str):
    return _json(sakura_get_relationship())


_SLASH_HANDLERS = {
    "schema": _slash_schema,
    "graph": _slash_graph,
    "facts": _slash_facts,
    "relationship": _slash_relationship,
}


def register(ctx: Any) -> None:
    tools = [
        (
            "create_entities",
            "Create entities in the knowledge graph. Accepts a list of {name, type, observations?}. Entity types: person, device, place, interest, tool, event, skill. If entity already exists (same name + type), observations are added instead.",
            {"type": "object", "properties": {"entities": {"type": "array", "items": {"type": "object", "properties": {"name": {"type": "string"}, "type": {"type": "string"}, "observations": {"type": "array", "items": {"type": "string"}}}}, "description": "List of entities to create"}}, "required": ["entities"]},
            _tool_create_entities,
        ),
        (
            "read_graph",
            "Read the entire knowledge graph. Returns all entities with their observations and all relations. No parameters needed.",
            {"type": "object", "properties": {}},
            _tool_read_graph,
        ),
        (
            "search_nodes",
            "Search entities by name or observations. Uses fuzzy LIKE matching.",
            {"type": "object", "properties": {"query": {"type": "string", "description": "Search text"}}, "required": ["query"]},
            _tool_search_nodes,
        ),
        (
            "add_observations",
            "Add observations (facts) to an existing entity. Entity can be referenced by name or ID. Observations can be strings or {key, value} pairs.",
            {"type": "object", "properties": {"entity": {"type": "string", "description": "Entity name or ID"}, "observations": {"type": "array", "items": {"type": "string"}, "description": "Facts to add"}}, "required": ["entity", "observations"]},
            _tool_add_observations,
        ),
        (
            "create_relations",
            "Create directed relations between entities. relationType options: owns (user->device), visited (user->place), interested_in (user->interest), knows (user->person), works_with (person->person), located_in (place->place).",
            {"type": "object", "properties": {"relations": {"type": "array", "items": {"type": "object", "properties": {"source": {"type": "string"}, "target": {"type": "string"}, "type": {"type": "string"}}, "required": ["source", "target", "type"]}}}, "required": ["relations"]},
            _tool_create_relations,
        ),
        (
            "delete_observations",
            "Delete specific observations from an entity by key.",
            {"type": "object", "properties": {"entity": {"type": "string"}, "keys": {"type": "array", "items": {"type": "string"}, "description": "Observation keys to delete"}}, "required": ["entity", "keys"]},
            _tool_delete_observations,
        ),
        (
            "delete_entities",
            "Delete entities and all their observations from the graph.",
            {"type": "object", "properties": {"entities": {"type": "array", "items": {"type": "string"}, "description": "Entity names or IDs"}}, "required": ["entities"]},
            _tool_delete_entities,
        ),
        (
            "sakura_get_facts",
            "Read Sakura's immutable background facts (birthplace, education, work history, etc.). Once set, facts cannot be modified. Returns all stored facts.",
            {"type": "object", "properties": {}},
            _tool_sakura_get_facts,
        ),
        (
            "sakura_set_fact",
            "Set an immutable Sakura fact. The item acts as a unique key - once set, it can never be overwritten (server enforces this). trigger is optional context (e.g. \"2026-07-10 conversation\").",
            {"type": "object", "properties": {"item": {"type": "string", "description": "Fact name"}, "value": {"type": "string", "description": "Fact content"}, "trigger": {"type": "string", "description": "When/how confirmed"}}, "required": ["item", "value"]},
            _tool_sakura_set_fact,
        ),
        (
            "sakura_get_relationship",
            "Read the current relationship state with the user. Returns temperature (neutral/warm/very close/cool) and optional note explaining the current state.",
            {"type": "object", "properties": {}},
            _tool_sakura_get_relationship,
        ),
        (
            "sakura_set_relationship",
            "Update the relationship state. temperature must be one of: neutral, warm, very close, cool. Note is optional context explaining why.",
            {"type": "object", "properties": {"temperature": {"type": "string", "description": "neutral, warm, very close, or cool"}, "note": {"type": "string", "description": "Why the change"}}, "required": ["temperature"]},
            _tool_sakura_set_relationship,
        ),
    ]

    for name, desc, schema, handler in tools:
        ctx.register_tool(
            name=name,
            toolset="memory",
            schema={"name": name, "description": desc, "parameters": schema},
            handler=handler,
            check_fn=lambda: True,
            requires_env=[],
        )

    def _slash_handler(raw_args: str):
        raw_args = raw_args.strip()
        if not raw_args:
            return "**sakura-memory** - knowledge graph tools\n\n`/memory schema` - entity & relation types\n`/memory graph` - read full graph\n`/memory facts` - Sakura's facts\n`/memory relationship` - current relationship state\n\nTools: create_entities, read_graph, search_nodes, add_observations, create_relations, delete_observations, delete_entities, sakura_get_facts, sakura_set_fact, sakura_get_relationship, sakura_set_relationship"
        parts = raw_args.split(None, 1)
        cmd = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""
        h = _SLASH_HANDLERS.get(cmd)
        if h:
            return h(rest)
        return f"Unknown subcommand: `{cmd}`. Use: schema, graph, facts, relationship"

    ctx.register_command(
        name="memory",
        handler=_slash_handler,
        description="Sakura Memory - knowledge graph management",
        args_hint="schema | graph | facts | relationship",
    )

    logger.info("sakura-memory plugin registered: 11 tools (memory toolset) + /memory slash command")
