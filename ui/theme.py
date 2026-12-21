"""Backwards-compatible theme module delegating to the semantic design system."""

from __future__ import annotations

from ui.design_system import DARK_TOKENS, LIGHT_TOKENS, build_stylesheet

STUDIO_DARK_QSS = build_stylesheet(DARK_TOKENS)
STUDIO_LIGHT_QSS = build_stylesheet(LIGHT_TOKENS)
