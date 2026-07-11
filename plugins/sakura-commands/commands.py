"""Custom Telegram slash commands for Sakura (/system, /ping)."""

from __future__ import annotations

import json
import logging
import os
import platform as _platform
import sqlite3
import time
from datetime import timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ── helper utilities ────────────────────────────────────────────────────────


def _get_gateway_uptime() -> str:
    try:
        import psutil

        proc = psutil.Process(os.getpid())
        delta = time.time() - proc.create_time()
        hours = int(delta // 3600)
        minutes = int((delta % 3600) // 60)
        seconds = int(delta % 60)
        if hours:
            return f"{hours}h {minutes}m {seconds}s"
        return f"{minutes}m {seconds}s"
    except Exception:
        return "unknown"


def _get_uptime_hms() -> str:
    try:
        import psutil

        proc = psutil.Process(os.getpid())
        uptime = timedelta(seconds=time.time() - proc.create_time())
        return str(uptime).split(".")[0]
    except Exception:
        return "unknown"


def _get_state_db_path() -> Path:
    from hermes_constants import get_hermes_home

    return get_hermes_home() / "state.db"


# ── /ping handler ────────────────────────────────────────────────────────────


def _handle_ping(raw_args: str) -> str:
    _ = raw_args
    uptime_str = _get_uptime_hms()

    session_count = 0
    db_path = _get_state_db_path()
    if db_path.exists():
        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.execute("SELECT COUNT(*) FROM sessions")
            row = cursor.fetchone()
            if row:
                session_count = row[0]
            conn.close()
        except Exception:
            pass

    active = 0
    try:
        from hermes_constants import get_hermes_home

        state_file = get_hermes_home() / "gateway_state.json"
        if state_file.exists():
            state = json.loads(state_file.read_text(encoding="utf-8"))
            active = state.get("active_agents", 0)
    except Exception:
        pass

    model = "?"
    try:
        from gateway.run import _resolve_gateway_model

        model = _resolve_gateway_model() or "?"
    except Exception:
        pass

    return (
        "\U0001f3d3 pong ((\u25d5\u203f\u25d5)\u273f)\n"
        f"\u2022 Uptime: `{uptime_str}`\n"
        f"\u2022 Sessions: `{session_count}`\n"
        f"\u2022 Active agents: `{active}`\n"
        f"\u2022 Model: `{model}`"
    )


# ── /system handler ──────────────────────────────────────────────────────────


def _handle_system(raw_args: str) -> str:
    _ = raw_args
    lines = []

    try:
        import psutil

        lines.append("System")
        lines.append(f"Host: `{_platform.node() or 'unknown'}`")
        lines.append(f"OS: `{_platform.system()} {_platform.release()}`")

        cpu = _platform.processor() or _platform.machine()
        cpu_pct = psutil.cpu_percent(interval=0.5)
        cpu_count = psutil.cpu_count(logical=True)
        lines.append(f"CPU: `{cpu}` ({cpu_count} cores, `{cpu_pct}%` usage)")

        mem = psutil.virtual_memory()
        lines.append(
            f"RAM: `{mem.used // (1024**3)}` / `{mem.total // (1024**3)}` GB "
            f"(`{mem.percent}%`)"
        )

        disk = psutil.disk_usage(os.getcwd())
        lines.append(
            f"Disk: `{disk.used // (1024**3)}` / `{disk.total // (1024**3)}` GB "
            f"(`{disk.percent}%`)"
        )

        lines.append(f"Python: `{_platform.python_version()}`")
        lines.append(f"PID: `{os.getpid()}`")

        uptime = _get_gateway_uptime()
        lines.append(f"Gateway uptime: `{uptime}`")

        boot = time.time() - psutil.boot_time()
        boot_hours = int(boot // 3600)
        boot_minutes = int((boot % 3600) // 60)
        if boot_hours:
            lines.append(f"Host uptime: `{boot_hours}h {boot_minutes}m`")
        else:
            lines.append(f"Host uptime: `{boot_minutes}m`")

    except ImportError:
        lines.append("System")
        lines.append(f"Host: `{_platform.node() or 'unknown'}`")
        lines.append(f"OS: `{_platform.system()} {_platform.release()}`")
        lines.append(f"CPU: `{_platform.processor() or _platform.machine()}`")
        lines.append(f"Python: `{_platform.python_version()}`")
        lines.append(f"PID: `{os.getpid()}`")
        lines.append("(install `psutil` for full system details)")

    return "\n".join(lines)


# ── registration ─────────────────────────────────────────────────────────────


def register_commands(ctx: Any) -> None:
    ctx.register_command(
        "system",
        handler=_handle_system,
        description="Show host device info and system status",
        args_hint="",
    )
    ctx.register_command(
        "ping",
        handler=_handle_ping,
        description="Check gateway responsiveness and uptime",
        args_hint="",
    )
