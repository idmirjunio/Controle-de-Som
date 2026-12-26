"""
Easy Effects coexistence helpers (Phase 1).

Detect when a playback stream sits on an EE processing sink so NativMix can
pause auto-routing while still applying volume/mute on the stream itself.
"""

from __future__ import annotations


def is_easyeffects_sink(sink_name: str | None) -> bool:
    """True when *sink_name* is an Easy Effects playback (output) processing sink."""
    if not sink_name:
        return False
    name = sink_name.strip().lower()
    if not name:
        return False
    # Capture / input side — not a playback hold target.
    if name == "easyeffects_source" or name.endswith("_source"):
        return False
    return name == "easyeffects_sink" or name.startswith("easyeffects_")
