"""Sakura Memory Graph - SQLite-backed knowledge graph store."""

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

_DB: Optional[sqlite3.Connection] = None


def _db_path() -> Path:
    # Plugin lives at <profile>/plugins/sakura-memory/memory_graph.py
    # DB lives at <profile>/sakura-memory.db
    return Path(__file__).resolve().parent.parent.parent / "sakura-memory.db"


def _get_db() -> sqlite3.Connection:
    global _DB
    if _DB is None:
        p = _db_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        _DB = sqlite3.connect(str(p))
        _DB.row_factory = sqlite3.Row
        _init_schema(_DB)
    return _DB


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _init_schema(db: sqlite3.Connection) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS entities (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id TEXT NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS relations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            target TEXT NOT NULL,
            relation_type TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(source, target, relation_type)
        );
        CREATE TABLE IF NOT EXISTS sakura_facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT UNIQUE NOT NULL,
            value TEXT NOT NULL,
            trigger TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sakura_relationship (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            temperature TEXT NOT NULL DEFAULT 'neutral',
            note TEXT,
            updated_at TEXT NOT NULL
        );
    """)
    db.execute(
        "INSERT OR IGNORE INTO sakura_relationship (id, temperature, note, updated_at) VALUES (1, 'neutral', NULL, ?)",
        (_now(),)
    )
    db.commit()


def create_entities(entities: list) -> dict:
    """entities: [{name, type, entityType?, observations?}]"""
    db = _get_db()
    created = []
    skipped = []
    ts = _now()
    for ent in entities:
        name = (ent.get("name") or ent.get("entityName", "")).strip()
        if not name:
            continue
        etype = (ent.get("type") or ent.get("entityType") or ent.get("entity_type", "")).strip()
        eid = str(uuid.uuid4())
        existing_id = None
        row = db.execute("SELECT id FROM entities WHERE name = ? AND entity_type = ?", (name, etype)).fetchone()
        if row:
            existing_id = row["id"]
        else:
            db.execute("INSERT INTO entities (id, name, entity_type, created_at) VALUES (?, ?, ?, ?)",
                        (eid, name, etype, ts))
            existing_id = eid
            created.append({"id": existing_id, "name": name, "type": etype})
        obs = ent.get("observations") or []
        if obs:
            for o in obs:
                add_observations(str(existing_id), [o] if isinstance(o, str) else o)
        if row:
            skipped.append({"id": existing_id, "name": name})
    db.commit()
    return {"created": created, "existing": skipped}


def add_observations(entity_ref: str, observations: list) -> dict:
    """observations: list of strings or {key, value} dicts. entity_ref = id or name."""
    db = _get_db()
    eid = _resolve_entity_id(db, entity_ref)
    if not eid:
        return {"success": False, "error": f"Entity not found: {entity_ref}"}
    ts = _now()
    n = 0
    for o in observations:
        if isinstance(o, str):
            key = o.split("=")[0].strip() if "=" in o else "fact"
            value = o.split("=", 1)[1].strip() if "=" in o else o
        elif isinstance(o, dict):
            key = o.get("key", "fact")
            value = o.get("value", str(o))
        else:
            continue
        existing = db.execute("SELECT id FROM observations WHERE entity_id = ? AND key = ?", (eid, key)).fetchone()
        if existing:
            db.execute("UPDATE observations SET value = ?, updated_at = ? WHERE id = ?",
                       (value, ts, existing["id"]))
        else:
            db.execute("INSERT INTO observations (entity_id, key, value, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                       (eid, key, value, ts, ts))
        n += 1
    db.commit()
    return {"success": True, "updated": n}


def delete_observations(entity_ref: str, keys: list) -> dict:
    db = _get_db()
    eid = _resolve_entity_id(db, entity_ref)
    if not eid:
        return {"success": False, "error": f"Entity not found: {entity_ref}"}
    n = 0
    for k in keys:
        cur = db.execute("DELETE FROM observations WHERE entity_id = ? AND key = ?", (eid, k))
        n += cur.rowcount
    db.commit()
    return {"success": True, "deleted": n}


def delete_entities(entity_refs: list) -> dict:
    db = _get_db()
    n = 0
    for ref in entity_refs:
        eid = _resolve_entity_id(db, ref)
        if eid:
            db.execute("DELETE FROM observations WHERE entity_id = ?", (eid,))
            db.execute("DELETE FROM entities WHERE id = ?", (eid,))
            n += 1
    db.commit()
    return {"success": True, "deleted": n}


def create_relations(relations: list) -> dict:
    """relations: [{source, target, type, relationType?}]"""
    db = _get_db()
    created = []
    ts = _now()
    for r in relations:
        src = r.get("source", "").strip()
        tgt = r.get("target", "").strip()
        rtype = (r.get("type") or r.get("relationType") or r.get("relation_type", "")).strip()
        if not src or not tgt:
            continue
        row = db.execute("SELECT id FROM relations WHERE source = ? AND target = ? AND relation_type = ?",
                          (src, tgt, rtype)).fetchone()
        if not row:
            db.execute("INSERT INTO relations (source, target, relation_type, created_at) VALUES (?, ?, ?, ?)",
                       (src, tgt, rtype, ts))
            created.append({"source": src, "target": tgt, "type": rtype})
    db.commit()
    return {"created": created}


def read_graph() -> dict:
    db = _get_db()
    entities = {}
    for row in db.execute("SELECT id, name, entity_type, created_at FROM entities"):
        entities[row["name"]] = {
            "id": row["id"],
            "name": row["name"],
            "type": row["entity_type"],
            "observations": {}
        }
    for row in db.execute("SELECT e.name, o.key, o.value FROM observations o JOIN entities e ON e.id = o.entity_id"):
        if row["name"] in entities:
            entities[row["name"]]["observations"][row["key"]] = row["value"]
    relations = []
    for row in db.execute("SELECT source, target, relation_type, created_at FROM relations"):
        relations.append({"source": row["source"], "target": row["target"], "type": row["relation_type"]})
    return {"entities": entities, "relations": relations}


def search_nodes(query: str) -> dict:
    db = _get_db()
    results = []
    like = f"%{query}%"
    for row in db.execute(
        "SELECT name, entity_type FROM entities WHERE name LIKE ? UNION SELECT e.name, e.entity_type FROM observations o JOIN entities e ON e.id = o.entity_id WHERE o.value LIKE ? OR o.key LIKE ?",
        (like, like, like)
    ):
        results.append({"name": row["name"], "type": row["entity_type"]})
    return {"results": results}


def sakura_get_facts() -> dict:
    db = _get_db()
    facts = {}
    for row in db.execute("SELECT item, value, trigger, created_at FROM sakura_facts"):
        facts[row["item"]] = {"value": row["value"], "trigger": row["trigger"], "created_at": row["created_at"]}
    return {"facts": facts}


def sakura_set_fact(item: str, value: str, trigger=None) -> dict:
    db = _get_db()
    ts = _now()
    existing = db.execute("SELECT id FROM sakura_facts WHERE item = ?", (item,)).fetchone()
    if existing:
        return {"success": False, "error": f"Fact '{item}' is immutable - already set.", "existing": True}
    db.execute("INSERT INTO sakura_facts (item, value, trigger, created_at) VALUES (?, ?, ?, ?)",
               (item, value, trigger, ts))
    db.commit()
    return {"success": True, "item": item, "value": value}


def sakura_get_relationship() -> dict:
    db = _get_db()
    row = db.execute("SELECT temperature, note, updated_at FROM sakura_relationship WHERE id = 1").fetchone()
    if row:
        return {"temperature": row["temperature"], "note": row["note"], "updated_at": row["updated_at"]}
    return {"temperature": "neutral", "note": None, "updated_at": None}


def sakura_set_relationship(temperature: str, note=None) -> dict:
    valid = {"neutral", "warm", "very close", "cool"}
    if temperature not in valid:
        return {"success": False, "error": f"temperature must be one of {sorted(valid)}, got \"{temperature}\""}
    db = _get_db()
    ts = _now()
    db.execute("UPDATE sakura_relationship SET temperature = ?, note = ?, updated_at = ? WHERE id = 1",
               (temperature, note, ts))
    db.commit()
    return {"success": True, "temperature": temperature, "note": note}


def _resolve_entity_id(db: sqlite3.Connection, ref: str):
    if not ref:
        return None
    row = db.execute("SELECT id FROM entities WHERE id = ?", (ref,)).fetchone()
    if row:
        return row["id"]
    row = db.execute("SELECT id FROM entities WHERE name = ?", (ref,)).fetchone()
    if row:
        return row["id"]
    return None


ENTITY_SCHEMA = {
    "person": "User or known contact (name, role, bio)",
    "device": "Hardware owned (ROG_Flow_Z13, iPhone_15_Pro)",
    "place": "Location visited or referenced (Hakone, Tokyo)",
    "interest": "Activity or interest (summer_festival_2026, photography)",
    "tool": "Software or installed tool (ffmpeg, vscode)",
    "event": "Event attended (WWDC_2026, company_retreat)",
    "skill": "Skill or ability (Python, Japanese_N1)"
}

RELATION_SCHEMA = {
    "owns": "user -> device",
    "visited": "user -> place",
    "interested_in": "user -> interest",
    "knows": "user -> person",
    "works_with": "person -> person",
    "located_in": "place -> place"
}
