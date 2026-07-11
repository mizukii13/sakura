"""Sakura shared slash commands plugin — registers /system and /ping."""

from __future__ import annotations

from .commands import register_commands as _register_commands


def register(ctx) -> None:
    _register_commands(ctx)
