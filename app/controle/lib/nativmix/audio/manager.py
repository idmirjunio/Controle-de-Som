# Controle de Som, 25/12/2026 — adaptação local do NativMix 1.1.4 (GPL-3.0-or-later)
"""
Linux audio backend: PipeWireManager

Listens to PipeWire/PulseAudio sink-input events via pulsectl and manages
per-stream volume control. Runs inside a QThread to keep the GUI responsive.

Key design: Two-Stage Mute-Catch (Rule 11)
-------------------------------------------
Stage 1 – Reflex (on 'new' event):
    When a new sink_input appears, immediately mute it BEFORE trying to
    identify the application. At this point no metadata is available yet.

Stage 2 – Resolution (on 'change' event):
    When the 'change' event fires for the same index, read application.process.id
    and resolve the real application name. Then apply the correct volume from the
    channel mapping and restore the channel mute state (unmute only if the
    channel is not muted).

This prevents the "audio blast" caused by new streams starting at 100% volume
before they can be identified and volume-controlled.

---------------------------------------------------------------------------
Setup & Installation Info (CachyOS / Arch Linux)
---------------------------------------------------------------------------
To test this module or NativMix locally, ensure you have the required
packages installed. `pulsectl` is strictly required for PipeWire routing.

For local development / testing without AUR:
  sudo pacman -S python-pulsectl python-pyqt6 python-pyserial python-setproctitle

Or using a venv:
  python -m venv .venv && source .venv/bin/activate
  pip install pulsectl PyQt6 pyserial setproctitle
---------------------------------------------------------------------------
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Any

import pulsectl
from PyQt6.QtCore import QThread, QTimer, pyqtSignal, pyqtSlot

from nativmix.audio.base import AudioBackendBase, StreamInfo
from nativmix.audio.easyeffects_hold import is_easyeffects_sink
from nativmix.utils.config_manager import ConfigManager
from nativmix.utils.proc_resolver import invalidate_cache, is_generic_pa_name, resolve_stream_app_name

logger = logging.getLogger(__name__)

# Volume applied immediately on 'new' event as a safety floor
_SAFETY_VOLUME: float = 0.0  # fully muted until we know who this stream belongs to


@dataclass
class _PendingStream:
    """Tracks a stream that has been muted but not yet identified."""

    index: int


def _pa_name_fallback(proplist: dict[str, str]) -> str:
    """
    Pulse/PipeWire display-name fallback chain for stream matching.

    Must stay aligned with `_AudioListenerThread._build_stream_info` and the
    project fallback rule: application.name → binary → media.name → Unknown.

    Native PipeWire clients (e.g. Strawberry) often omit application.name and
    application.process.binary; without media.name they resolve as "Unknown"
    and lose their assigned volume.
    """
    return (
        str(proplist.get("application.name", "") or "")
        or str(proplist.get("application.process.binary", "") or "")
        or str(proplist.get("media.name", "") or "")
        or str(proplist.get("node.name", "") or "")
        or "Unknown"
    )


def _stream_process_binary(proplist: dict[str, str]) -> str:
    """``application.process.binary`` from a Pulse/PipeWire proplist."""
    return str(proplist.get("application.process.binary", "") or "")


def _resolve_stream_name(pid: int, props: dict[str, str]) -> str:
    """App name for a stream; Flatpak-safe against foreign PID namespaces."""
    return resolve_stream_app_name(
        pid,
        fallback=_pa_name_fallback(props),
        stream_binary=_stream_process_binary(props),
    )


def _is_internal_stream(proplist: dict[str, str]) -> bool:
    """
    Unified filter for internal, system, or NativMix-managed streams.
    Returns True if the stream should be HIDDEN from both the main list
    and the "Other Apps" tooltip.
    """
    if proplist.get("node.name","").startswith("som31.") or proplist.get("application.name") == "Teste de caixas":
        return True
    app_name = _pa_name_fallback(proplist)
    media_class = proplist.get("media.class", "").lower()

    # Filter by common system/monitor keywords
    keywords = ["loopback", "monitor", "peak detect", "dummy", "speech-dispatcher", "nativmix"]
    name_lower = app_name.lower()

    if any(kd in name_lower for kd in keywords):
        return True

    if "monitor" in media_class or "loopback" in media_class:
        return True

    return False


class _AudioListenerThread(QThread):
    """
    Background thread that subscribes to PulseAudio/PipeWire events.

    Signals
    -------
    stream_added(StreamInfo)
        Emitted when a new stream is fully identified and ready to be mapped.
    stream_removed(int)
        Emitted when a stream has been removed (index is passed).
    stream_changed(StreamInfo)
        Emitted when the volume or mute state of a known stream changes.
    """

    stream_added = pyqtSignal(object)  # StreamInfo
    stream_removed = pyqtSignal(int)  # sink_input index
    stream_changed = pyqtSignal(object)  # StreamInfo
    status_changed = pyqtSignal(str, str)  # (status_type, message)

    def __init__(self, config: ConfigManager, parent: Any = None) -> None:
        super().__init__(parent)
        self._config = config
        self._running = False
        # Thread-safe dictionary to detach from GUI / Config updates
        # Format: { channel_index: {'vol': float, 'muted': bool, 'apps': list[str]} }
        self.channel_states: dict[int, dict] = {}
        self._states_lock = threading.Lock()
        # Track streams muted by the reflex stage
        self._reflex_muted: set[int] = set()
        # Track streams we have already emitted `stream_added` for
        self._known_streams: set[int] = set()
        self._pulse: pulsectl.Pulse | None = None
        self._resolver: pulsectl.Pulse | None = None  # Second connection for lookups/actions
        # Cooldown: tracks last routing timestamp per sink_input index to
        # suppress duplicate log lines from audit + stream_changed race.
        self._recently_routed: dict[int, float] = {}
        # Deduplication: last known (volume, muted, app_name) per stream index.
        # PipeWire emits one change event per property update (vol, mute,
        # proplist, routing …), so a single stream start can fire 20+ events
        # with identical vol/mute.  We skip the full IPC+routing path when
        # nothing audio-relevant has actually changed.
        # app_name is included so a late identity resolve (generic → real app)
        # still triggers volume/mute/routing reconnect without a fader nudge.
        self._stream_last_state: dict[int, tuple[float, bool, str]] = {}

    # ------------------------------------------------------------------
    # Thread lifecycle
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Main loop running inside the worker thread."""
        self._running = True
        logger.info("AudioListenerThread started")
        self.status_changed.emit("connecting", "Connecting to PipeWire...")

        try:
            # We use TWO connections:
            # 1. 'pulse' for the blocking event_listen loop
            # 2. 'resolver' for all information requests (info) and actions (volume/mute)
            # This prevents SIGSEGV crashes caused by re-entrant calls in the callback thread.
            with pulsectl.Pulse("nativmix-listener") as pulse, pulsectl.Pulse("nativmix-resolver") as resolver:
                self._pulse = pulse
                self._resolver = resolver

                # 1. Fetch currently existing streams
                try:
                    for si in resolver.sink_input_list():
                        if _is_internal_stream(dict(si.proplist)):
                            continue

                        info = self._build_stream_info(si)
                        if info:
                            self._known_streams.add(si.index)
                            self._apply_auto_reconnect(resolver, info)
                            self.stream_added.emit(info)
                except pulsectl.PulseError as exc:
                    logger.warning("Could not list initial streams: %s", exc)

                # 2. Subscribe to future events
                pulse.event_mask_set("sink_input")
                pulse.event_callback_set(self._on_event)

                self.status_changed.emit("stable", "PipeWire connected")
                logger.info("Listening for PulseAudio sink_input events …")
                # Block and process events in 100ms chunks
                while self._running:
                    try:
                        pulse.event_listen(timeout=0.1)
                    except pulsectl.PulseLoopStop:
                        break
                    except Exception as e:
                        logger.error("Error in pulse event_listen: %s", e)
                        break

            logger.info("AudioListenerThread finished cleanly")

        except pulsectl.PulseError as exc:
            logger.error("PulseAudio connection error: %s", exc)
            self.status_changed.emit("error_temporary", str(exc))
        except Exception as exc:
            logger.exception("Unhandled crash in AudioListenerThread")
            self.status_changed.emit("error_critical", str(exc))

    def stop(self) -> None:
        """Signal the thread to stop and wait for it to finish (with timeout)."""
        self._running = False
        if not self.wait(2000):
            logger.warning("AudioListenerThread did not stop in time, terminating...")
            self.terminate()
            # Strategy B: bounded wait after terminate() so libpulse blocked on
            # a dead PipeWire socket during system shutdown cannot hang forever.
            if not self.wait(1000):
                logger.error("AudioListenerThread still alive after terminate — abandoning")

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------

    def _on_event(self, event: pulsectl.PulseEventInfo) -> None:
        """Called by pulsectl for every subscribed event."""
        if not self._pulse:
            return

        try:
            if event.facility == pulsectl.PulseEventFacilityEnum.sink_input:
                if event.t in (pulsectl.PulseEventTypeEnum.new, pulsectl.PulseEventTypeEnum.change):
                    # Stage 2: Resolution - Resolve and Reconnect
                    # We MUST use the separate 'resolver' connection here.
                    if not self._resolver:
                        return
                    try:
                        si = self._resolver.sink_input_info(event.index)
                        if si and not isinstance(si, int):
                            props = getattr(si, "proplist", {})
                            if not hasattr(props, "get") and not isinstance(props, dict):
                                props = {}
                            if _is_internal_stream(dict(props)):
                                # Ensure we clean up any reflex mute even for internal streams
                                if event.index in self._reflex_muted:
                                    try:
                                        self._resolver.sink_input_mute(event.index, mute=False)
                                        self._reflex_muted.remove(event.index)
                                    except pulsectl.PulseError:
                                        pass
                                return
                        else:
                            # Cleanup reflex mute even if we can't get info (e.g. vanished)
                            if event.index in self._reflex_muted:
                                self._reflex_muted.remove(event.index)
                            return
                    except (pulsectl.PulseIndexError, pulsectl.PulseError):
                        if event.index in self._reflex_muted:
                            self._reflex_muted.remove(event.index)
                        return

                    info = self._build_stream_info(si)
                    if info:
                        # Deduplication: skip full IPC+routing when vol/mute/
                        # resolved app name haven't changed and this is an
                        # already-known stream that is not pending a reflex
                        # unmute.  PipeWire fires one change event per property
                        # (proplist, routing, format …), so a stream start can
                        # produce 20+ events with identical audio state.
                        current_state = (info.volume, info.muted, info.app_name)
                        last_state = self._stream_last_state.get(event.index)
                        self._stream_last_state[event.index] = current_state
                        if (
                            last_state == current_state
                            and event.index in self._known_streams
                            and event.index not in self._reflex_muted
                        ):
                            return  # metadata-only update — no audio action needed

                        # Protect newly mapped streams only. Never mute an unrelated app.
                        if (event.index not in self._known_streams and not info.muted
                                and self._resolve_target_channel(info.app_name) is not None):
                            try:
                                self._resolver.sink_input_mute(info.index, mute=True)
                                self._reflex_muted.add(info.index)
                            except pulsectl.PulseError:
                                pass
                        self._apply_auto_reconnect(self._resolver, info)

                        # End reflex stage: unmute unless the mapped channel is muted
                        if event.index in self._reflex_muted:
                            self._apply_post_reflex_mute(self._resolver, info)
                            self._reflex_muted.remove(event.index)

                        self.stream_changed.emit(info)
                        if event.index not in self._known_streams:
                            self._known_streams.add(event.index)
                            self.stream_added.emit(info)

                elif event.t == pulsectl.PulseEventTypeEnum.remove:
                    if event.index in self._known_streams:
                        self._known_streams.remove(event.index)
                    if event.index in self._reflex_muted:
                        self._reflex_muted.remove(event.index)
                    self._stream_last_state.pop(event.index, None)
                    self._recently_routed.pop(event.index, None)
                    self.stream_removed.emit(event.index)

        except Exception as e:
            logger.error("Listener Error: %s", e)

    def _resolve_target_channel(self, app_name: str) -> int | None:
        """Use only the current volume-channel snapshot, including the fallback group."""
        name = app_name.lower()
        if name == "other apps":
            return None
        fallback = None
        with self._states_lock:
            for channel, state in self.channel_states.items():
                if state.get("mode") == "hardware":
                    continue
                for app in state.get("apps", []):
                    key = app.lower()
                    if key == name:
                        return channel
                    if key == "other apps":
                        fallback = channel
        return fallback

    def _desired_channel_mute(self, app_name: str) -> bool:
        """Return the mapped channel's mute flag, or False if unmapped."""
        target_ch = self._resolve_target_channel(app_name)
        if target_ch is None:
            return False
        with self._states_lock:
            state = self.channel_states.get(target_ch, {})
        return bool(state.get("muted", False))

    def _apply_post_reflex_mute(self, pulse: pulsectl.Pulse, info: StreamInfo) -> None:
        """
        End the reflex mute stage: unmute unless the mapped channel is muted.

        Unmapped streams always unmute. Mapped streams (including Other Apps)
        restore channel mute from channel_states.
        """
        desired = self._desired_channel_mute(info.app_name)
        try:
            pulse.sink_input_mute(info.index, mute=desired)
        except pulsectl.PulseError as exc:
            logger.debug(
                "Post-reflex mute apply failed for %s (idx=%d muted=%s): %s",
                info.app_name,
                info.index,
                desired,
                exc,
            )

    def _apply_auto_reconnect(self, pulse: pulsectl.Pulse, info: StreamInfo) -> None:
        """Apply volume and destination routing based on persistence config."""
        # 1. Exact mapping or Other Apps catch-all
        target_ch = self._resolve_target_channel(info.app_name)
        if target_ch is None:
            return

        # 2. Get state (from cache or config)
        with self._states_lock:
            state = self.channel_states.get(target_ch)
        if state is None:
            return
        vol = state["vol"]
        paused_apps = {str(n).lower() for n in state.get("routing_paused_apps", [])}
        routing_paused = info.app_name.lower() in paused_apps

        try:
            if not routing_paused:
                try:
                    stream = pulse.sink_input_info(info.index)
                    default = pulse.get_sink_by_name(pulse.server_info().default_sink_name)
                    if stream and stream.sink != default.index:
                        current = next((s.name for s in pulse.sink_list() if s.index == stream.sink), None)
                        now = time.monotonic()
                        if not is_easyeffects_sink(current) and now - self._recently_routed.get(info.index, -10) >= 2:
                            self._recently_routed[info.index] = now
                            pulse.sink_input_move(info.index, default.index)
                except (pulsectl.PulseError, AttributeError):
                    logger.debug("Default output unavailable for stream %d", info.index)

            with self._states_lock:
                latest = self.channel_states.get(target_ch)
                if latest != state:
                    return
            try:
                si_fresh = pulse.sink_input_info(info.index)
                if si_fresh and not isinstance(si_fresh, int):
                    if abs(si_fresh.volume.value_flat - vol) > 0.0001:
                        pulse.volume_set_all_chans(si_fresh, vol)
                elif si_fresh is None or isinstance(si_fresh, int):
                    logger.info(
                        "Received status ID (%s) instead of metadata object for %s, skipping volume sync",
                        si_fresh,
                        info.app_name,
                    )
            except (pulsectl.PulseError, TypeError, ValueError) as e:
                logger.debug("Minor: Could not sync volumes for %s: %s", info.app_name, e)

            desired_mute = bool(state.get("muted", False))
            try:
                if info.muted != desired_mute or info.index in self._reflex_muted:
                    pulse.sink_input_mute(info.index, mute=desired_mute)
            except pulsectl.PulseError as e:
                logger.debug("Could not apply channel mute on reconnect for %s: %s", info.app_name, e)
        except Exception as e:
            logger.error("Auto-reconnect process error for %s: %s", info.app_name, e)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_stream_info(sink_input: Any) -> StreamInfo | None:
        """
        Convert a pulsectl PulseSinkInputInfo into our StreamInfo dataclass.
        Returns None if sink_input is invalid (e.g. an integer status code).
        """
        if sink_input is None or isinstance(sink_input, int):
            # logger.debug("Cannot build StreamInfo: sink_input is %s", type(sink_input))
            return None

        # Robust Metadata Parsing (Fix for "Firefox-Bug")
        # Ensure proplist is actually a dictionary-like object.
        raw_props = getattr(sink_input, "proplist", {})
        if not hasattr(raw_props, "get") and not isinstance(raw_props, dict):
            logger.warning("Stream %d has invalid metadata (proplist type: %s)", sink_input.index, type(raw_props))
            props = {}
        else:
            props = dict(raw_props)

        pid_str = str(props.get("application.process.id", "0"))
        try:
            pid = int(pid_str)
        except (ValueError, TypeError):
            pid = 0

        # Determine a pa-level fallback in case /proc is unavailable (e.g. containers)
        pa_fallback = _pa_name_fallback(props)

        # Full /proc-based resolution with Electron/Chromium hack
        app_name = resolve_stream_app_name(
            pid,
            fallback=pa_fallback,
            stream_binary=_stream_process_binary(props),
        )

        # Warn when the name is still generic after resolution — this means
        # either pid=0 (virtual PipeWire node, unfixable) or the app is not
        # yet in the binary/Flatpak maps and needs a new entry.
        if is_generic_pa_name(app_name):
            if pid > 0:
                logger.debug(
                    "Unresolved generic stream: index=%d name=%r pid=%d — "
                    "add binary to _BINARY_MAP or _FLATPAK_APP_MAP",
                    sink_input.index,
                    app_name,
                    pid,
                )
            else:
                logger.debug(
                    "Virtual/anonymous stream: index=%d name=%r (pid=0, no proc info)",
                    sink_input.index,
                    app_name,
                )

        # Retrieve volume: take the average across all channels
        volume_values = sink_input.volume.values
        avg_volume = sum(volume_values) / len(volume_values) if volume_values else 0.0

        return StreamInfo(
            index=sink_input.index,
            app_name=app_name,
            pid=pid,
            volume=avg_volume,
            muted=bool(sink_input.mute),
            props=props,
        )


class PipeWireManager(AudioBackendBase):
    """
    Linux audio backend using pulsectl to control PipeWire/PulseAudio.

    Manages the listener thread and exposes volume/mute control methods
    that are safe to call from the main (GUI) thread.
    """

    mute_state_changed = pyqtSignal(int, bool)
    channel_volume_changed = pyqtSignal(int, float)
    other_apps_changed = pyqtSignal(list)
    routing_status_changed = pyqtSignal()  # active stream sinks may have changed
    status_changed = pyqtSignal(str, str)  # (status_type, message) — forwarded from _AudioListenerThread

    _BACKOFF_BASE: float = 2.0
    _BACKOFF_MAX: float = 60.0

    def __init__(self, config: ConfigManager | None = None, parent=None) -> None:
        super().__init__(parent)
        self._config: ConfigManager = config if config is not None else ConfigManager()
        self._thread: _AudioListenerThread | None = None
        self._running: bool = False
        self._restart_count: int = 0
        # Latest poti volumes received from ArduinoThread: channel → volume
        self._poti_volumes: dict[int, float] = {}
        # Currently active audio streams, keyed by sink_input index
        self._active_streams: dict[int, StreamInfo] = {}
        # Stores the explicit mute state per channel (from IPC hotkeys)
        self._channel_muted: dict[int, bool] = {}
        # Stores the physical slider volume at the moment the channel was muted
        self._muted_at_volume: dict[int, float] = {}
        # Reentrant lock protecting shared mutable dicts (_poti_volumes,
        # _channel_muted, _active_streams).  RLock is required because
        # apply_poti_volumes / apply_midi_volumes call toggle_mute, which
        # also acquires the lock on the same thread.
        self._state_lock = threading.RLock()
        self._last_other_apps: list[str] = []
        # Persistent pulsectl connection reused across all poti/MIDI volume
        # ticks.  Opening a new Pulse() on every tick (~10–60×/s) causes
        # libpulse C-heap churn that Python's GC does not promptly release,
        # leading to gradual RSS growth.  Lazily initialised on first use;
        # reconnected transparently on PulseError.
        self._vol_pulse: pulsectl.Pulse | None = None
        # Last volume sent to each Pulse target. Arduino emits a full channel
        # snapshot when any fader changes, so without this guard one noisy or
        # active fader re-applies every other channel on each tick. On GNOME,
        # repeated hardware sink writes can put pressure on gnome-shell
        # via volume-change handling even when the effective volume is unchanged.
        self._last_applied_volumes: dict[tuple[str, str], float] = {}
        # Debounce rapid stream add/remove events: coalesces multiple events
        # within 50 ms into a single get_active_streams() call.
        self._stream_refresh_timer = QTimer(self)
        self._stream_refresh_timer.setSingleShot(True)
        self._stream_refresh_timer.setInterval(50)
        self._stream_refresh_timer.timeout.connect(self.get_active_streams)

    # ------------------------------------------------------------------
    # Public stream access (for GUI)
    # ------------------------------------------------------------------

    def is_valid_app_stream(self, stream_info: StreamInfo | None) -> bool:
        """
        Standardized filter for manageable apps.
        Returns True if the app is valid/controllable.
        Returns False if it's an internal loopback, monitor, or system stream.
        """
        if stream_info is None:
            return False

        # 1. Base filter via proplist
        if _is_internal_stream(stream_info.props):
            return False

        if stream_info.app_name.lower() == "nativmix":
            return False

        return True

    def get_active_streams(self) -> list[StreamInfo]:
        """
        Return a snapshot of all currently active audio streams.
        """
        if not self._running:
            return []
        result: list[StreamInfo] = []
        try:
            with pulsectl.Pulse("nativmix-lister") as pulse:
                assigned_apps = self._get_all_assigned_apps()
                unmapped_found = []

                for si in pulse.sink_input_list():
                    info = _AudioListenerThread._build_stream_info(si)

                    if not self.is_valid_app_stream(info):
                        continue

                    result.append(info)
                    with self._state_lock:
                        self._active_streams[si.index] = info

                    # Check if unmapped (for Tooltip)
                    res_low = info.app_name.lower()
                    if res_low not in assigned_apps:
                        if info.app_name not in unmapped_found:
                            unmapped_found.append(info.app_name)

                # Emit unmapped apps list for the "Other Apps" tooltip
                unmapped_found.sort()
                if self._last_other_apps != unmapped_found:
                    self._last_other_apps = unmapped_found
                    self.other_apps_changed.emit(unmapped_found)

                self.routing_status_changed.emit()

        except pulsectl.PulseError as exc:
            logger.error("Failed to list active streams: %s", exc)
            with self._state_lock:
                return list(self._active_streams.values())

        return result

    def get_active_streams_debug(self) -> dict[str, Any]:
        """Return comprehensive info about detected apps and config for CLI debugging."""
        try:
            active = self.get_active_streams()
            assigned_apps = self._get_all_assigned_apps()

            # 1. Total active streams
            streams_list = []
            for info in active:
                streams_list.append(
                    {
                        "index": info.index,
                        "app_name": info.app_name,
                        "pid": info.pid,
                        "volume": round(info.volume, 2),
                        "muted": info.muted,
                        "binary": info.props.get("application.process.binary", "N/A"),
                        "class": info.props.get("media.class", "N/A"),
                        "is_unmapped": info.app_name.lower() not in assigned_apps,
                        "anonymous": (info.pid == 0 and is_generic_pa_name(info.app_name)),
                    }
                )

            # 2. Configured apps vs Running status
            config_report = {}
            active_names = {s.app_name.lower() for s in active}
            for ch in self._active_indices():
                apps = self._config.get_app_names(ch)
                if not apps:
                    continue

                ch_apps = []
                for a in apps:
                    ch_apps.append({"name": a, "is_running": a.lower() in active_names})
                config_report[f"Channel_{ch}"] = ch_apps

            return {
                "active_streams": streams_list,
                "configured_channels": config_report,
                "unmapped_summary": [s["app_name"] for s in streams_list if s["is_unmapped"]],
            }
        except Exception as e:
            logger.error("Debug apps failed: %s", e)
            return {"error": str(e)}

    # ------------------------------------------------------------------
    # Public API (AudioBackendBase)
    # ------------------------------------------------------------------

    def _active_indices(self) -> tuple[int, ...]:
        """Return stable channel indices that own stream or device levels."""
        start = self._config.hw_channel_count if self._config.input_mode == "midi_only" else 0
        return tuple(i for i in range(start, self._config.num_channels) if not self._config.is_detented(i))

    def _update_thread_states(self) -> None:
        """Pushes current config/volumes to the Listener thread safely.

        ``vol`` is the *effective* (crossfader-adjusted) value the listener
        must apply on reconnect / new streams. Base/GUI volumes stay in
        ``_poti_volumes`` / config and are never overwritten here.
        """
        if not self._thread:
            return

        with self._state_lock:
            states = {
                ch: {
                    "vol": self._effective_for_channel(ch, self._poti_volumes.get(ch, 0.5)),
                    "muted": self._channel_muted.get(ch, False),
                    "apps": self._config.get_app_names(ch),
                    "routing_paused_apps": self._config.get_routing_paused_apps(ch),
                    "mode": self._config.get_channel_mode(ch),
                }
                for ch in self._active_indices()
            }
        with self._thread._states_lock:
            self._thread.channel_states = states

    def start(self) -> None:
        """Start the background audio event listener thread."""
        if self._thread is not None and self._thread.isRunning():
            logger.warning("PipeWireManager.start() called but thread is already running")
            return

        self._running = True

        self._thread = _AudioListenerThread(config=self._config)
        self._wire_thread_signals(self._thread)

        # Seed _poti_volumes with last persisted channel volumes before the
        # thread starts scanning existing streams.  This ensures that MIDI
        # channels (which never get an automatic hardware tick on connect) use
        # the correct last-known position instead of the 0.5 fallback in
        # _update_thread_states / the 1.0 fallback in get_channel_volume.
        # Arduino channels are overwritten by the first hardware tick (~20 ms).
        with self._state_lock:
            for ch in self._active_indices():
                if ch not in self._poti_volumes:
                    self._poti_volumes[ch] = self._config.get_channel_volume(ch)

        self._update_thread_states()
        self._thread.start()

        self.sync_app_routes()
        logger.info("PipeWireManager started")

    def _wire_thread_signals(self, thread: _AudioListenerThread) -> None:
        """Connect all signals from a listener thread to our slots."""
        thread.stream_added.connect(self._on_stream_added)
        thread.stream_removed.connect(self._on_stream_removed)
        thread.stream_changed.connect(self._on_stream_changed)
        thread.status_changed.connect(self._on_thread_status_changed)
        thread.finished.connect(self._on_thread_finished)

    def _unwire_thread_signals(self, thread: _AudioListenerThread) -> None:
        """
        Disconnect all signals from a finished listener thread.

        Must be called before replacing self._thread to prevent duplicate
        slot invocations after a restart.  RuntimeError is silently ignored
        because pulsectl may have already cleaned up the Qt object.
        """
        try:
            thread.stream_added.disconnect(self._on_stream_added)
            thread.stream_removed.disconnect(self._on_stream_removed)
            thread.stream_changed.disconnect(self._on_stream_changed)
            thread.status_changed.disconnect(self._on_thread_status_changed)
            thread.finished.disconnect(self._on_thread_finished)
        except RuntimeError:
            pass  # Signal already disconnected — safe to ignore

    @pyqtSlot(str, str)
    def _on_thread_status_changed(self, status_type: str, message: str) -> None:
        """Forward status from the listener thread and reset restart counter on stable."""
        if status_type == "stable":
            self._restart_count = 0
        self.status_changed.emit(status_type, message)

    @pyqtSlot()
    def _on_thread_finished(self) -> None:
        """Restart the listener thread with exponential backoff if not intentionally stopped."""
        if not self._running:
            return  # intentional stop — do not restart

        wait = min(self._BACKOFF_BASE * (2**self._restart_count), self._BACKOFF_MAX)
        self._restart_count += 1
        logger.warning(
            "AudioListenerThread exited unexpectedly — restarting in %.0fs (attempt %d)",
            wait,
            self._restart_count,
        )
        self.status_changed.emit(
            "error_temporary",
            f"PipeWire lost — reconnecting in {wait:.0f}s...",
        )
        QTimer.singleShot(int(wait * 1000), self._restart_thread)

    @pyqtSlot()
    def _restart_thread(self) -> None:
        if not self._running:
            return
        logger.info("Restarting AudioListenerThread (attempt %d)", self._restart_count)

        # Disconnect the finished thread's signals BEFORE replacing the reference.
        # Without this, the old Qt object (kept alive as a child of PipeWireManager)
        # would retain live connections, causing duplicate slot invocations on the
        # next restart cycle.
        if self._thread is not None:
            self._unwire_thread_signals(self._thread)
            self._thread.deleteLater()

        self._thread = _AudioListenerThread(self._config)
        self._wire_thread_signals(self._thread)
        self._update_thread_states()
        self._thread.start()

        self.sync_app_routes()

    def stop(self) -> None:
        """Stop the listener thread gracefully."""
        self._running = False
        self._stream_refresh_timer.stop()
        # Flush MIDI CC volumes (set_channel_volume in-memory updates) to disk
        # so the next startup seeds _poti_volumes with the last known positions.
        try:
            self._config.save()
        except Exception as exc:
            logger.warning("Could not save config during stop: %s", exc)
        if self._thread is not None:
            # Disconnect first so no signals fire during or after stop().
            self._unwire_thread_signals(self._thread)
            self._thread.stop()
            self._thread.deleteLater()
            self._thread = None
        if self._vol_pulse is not None:
            try:
                self._vol_pulse.disconnect()
            except Exception:
                pass
            self._vol_pulse = None
        self._last_applied_volumes.clear()
        logger.debug("PipeWireManager stopped")

    def _get_vol_pulse(self) -> pulsectl.Pulse | None:
        """Return (and lazily reconnect) the persistent volume-ops connection.

        Reusing one long-lived connection instead of opening a new Pulse()
        on every poti/MIDI tick eliminates libpulse C-heap churn that would
        otherwise cause gradual RSS growth.
        """
        try:
            if self._vol_pulse is None:
                self._vol_pulse = pulsectl.Pulse("nativmix-vol-ops")
            return self._vol_pulse
        except Exception:
            self._vol_pulse = None
            return None

    def _should_apply_volume(self, target_type: str, target_id: str, volume: float) -> bool:
        """Return True if a target volume materially changed since our last write."""
        key = (target_type, target_id.lower())
        previous = self._last_applied_volumes.get(key)
        if previous is not None and abs(previous - volume) < 0.001:
            return False
        self._last_applied_volumes[key] = volume
        return True

    def _effective_for_channel(self, channel: int, base: float) -> float:
        """Apply crossfader gain to *base* for *channel*; base stays the stored/GUI value."""
        from nativmix.audio.crossfader import effective_volume

        # The USB channel that physically drives the crossfader position has no
        # apps assigned (it is control-only) — no gain to apply, nothing to mix.
        if self._config.is_detented(channel) or self._config.get_crossfader_usb_channel_index() == channel:
            return base
        return effective_volume(
            base,
            self._config.get_cross_side(channel),
            self._config.get_crossfader_position(),
            self._config.get_crossfader_enabled(),
        )

    def _is_crossfader_control_channel(self, channel: int) -> bool:
        """True if crossfader is enabled and *channel* is the USB control index.

        The poti/MIDI value for that index drives the crossfader position
        (see ``main.py``), not a mix volume — hardware/app volume
        apply must be skipped for it entirely.
        """
        if not self._config.get_crossfader_enabled():
            return False
        return self._config.get_crossfader_usb_channel_index() == channel

    def set_volume(self, stream_index: int, volume: float) -> None:
        """
        Set the linear volume [0.0–1.0] for a specific sink input.

        Safe to call from the main thread; opens its own short-lived
        Pulse connection so we don't share state with the listener thread.
        """
        volume = max(0.0, min(1.0, volume))
        try:
            with pulsectl.Pulse("nativmix-volume-setter") as pulse:
                inputs = pulse.sink_input_list()
                target = next((si for si in inputs if si.index == stream_index), None)
                if target is not None:
                    pulse.volume_set_all_chans(target, volume)
        except pulsectl.PulseError as exc:
            logger.error("set_volume(%d, %.2f) failed: %s", stream_index, volume, exc)

    def set_mute(self, stream_index: int, muted: bool) -> None:
        """Toggle the mute state of a specific sink input."""
        try:
            with pulsectl.Pulse("nativmix-mute-setter") as pulse:
                pulse.sink_input_mute(stream_index, mute=muted)
        except pulsectl.PulseError as exc:
            logger.error("set_mute(%d, %s) failed: %s", stream_index, muted, exc)

    # ------------------------------------------------------------------
    # Signal handlers (called on the main/GUI thread by Qt's signal dispatch)
    # ------------------------------------------------------------------

    def _on_stream_added(self, info: StreamInfo) -> None:
        """Slot: track stream."""
        with self._state_lock:
            self._active_streams[info.index] = info
        logger.debug("Stream added: [%d] %s (pid=%d, vol=%.2f)", info.index, info.app_name, info.pid, info.volume)
        if not self._stream_refresh_timer.isActive():
            self._stream_refresh_timer.start()

    def _on_stream_removed(self, index: int) -> None:
        """Slot: remove stream."""
        with self._state_lock:
            self._active_streams.pop(index, None)
        # Do NOT invalidate the PID cache here. PID→appname is stable for
        # the lifetime of a process; stream removal does not imply PID reuse.
        # Clearing on every removal causes cold-cache /proc walks for all
        # unrelated apps whenever any short-lived stream (e.g. Firefox media
        # elements) closes. Cache is cleared in _on_mapping_changed() when
        # the user actually changes an app assignment.
        logger.debug("Stream removed: [%d]", index)
        if not self._stream_refresh_timer.isActive():
            self._stream_refresh_timer.start()

    def _on_stream_changed(self, info: StreamInfo) -> None:
        """Slot: update cached stream info on change."""
        with self._state_lock:
            self._active_streams[info.index] = info
        logger.debug("Stream changed: [%d] %s vol=%.2f muted=%s", info.index, info.app_name, info.volume, info.muted)

    def get_app_sink_names(self) -> dict[str, str]:
        """
        Return lowercased app name → current playback sink name for active streams.

        Used by the GUI to dim apps that NativMix is not currently routing
        (Easy Effects hold or other external destination).
        """
        result: dict[str, str] = {}
        with self._state_lock:
            streams = list(self._active_streams.values())
        try:
            with pulsectl.Pulse("nativmix-app-sinks") as pulse:
                sink_names = {s.index: s.name for s in pulse.sink_list()}
                for info in streams:
                    name = (info.app_name or "").lower()
                    if not name:
                        continue
                    sink = None
                    try:
                        si = pulse.sink_input_info(info.index)
                        if si and not isinstance(si, int):
                            sink = sink_names.get(si.sink)
                    except pulsectl.PulseError:
                        sink = (info.props or {}).get("sink_name")
                    if sink:
                        result[name] = sink
        except pulsectl.PulseError as exc:
            logger.debug("get_app_sink_names failed: %s", exc)
        return result

    def on_mapping_changed(self, channel_index: int, app_names: list[str]) -> None:
        """
        Slot: called when the GUI updates a channel mapping via ConfigManager.

        Invalidates the PID cache so the new mapping takes effect immediately
        for already running streams without delay.
        """
        # Clear cache so we rescan and pick up the new app assignment instantly
        invalidate_cache()
        if self._config.is_detented(channel_index):
            self._update_thread_states()
            return

        base_volume = self._poti_volumes.get(channel_index, 0.5)
        current_volume = self._effective_for_channel(channel_index, base_volume)
        with self._state_lock:
            current_muted = self._channel_muted.get(channel_index, False)
        logger.debug(
            "Mapping changed: channel %d → %s (applying eff=%.2f base=%.2f muted=%s)",
            channel_index,
            app_names,
            current_volume,
            base_volume,
            current_muted,
        )

        # Publish mappings before the first stream write.
        self._update_thread_states()

        self.sync_app_routes(channel_index)
        for name in app_names:
            self._apply_volume_by_name(name, current_volume)
            self._apply_mute_by_name(name, current_muted)

    def sync_app_routes(self, only_channel: int | None = None) -> None:
        """Route mapped apps directly to the current output unless routing is paused."""
        active = self._active_indices()
        if not active or (only_channel is not None and only_channel not in active):
            return
        try:
            with pulsectl.Pulse("som31-app-routing") as pulse:
                default_sink = pulse.get_sink_by_name(pulse.server_info().default_sink_name)
                if default_sink is None:
                    return
                sink_by_index = {s.index: s.name for s in pulse.sink_list()}

                for si in pulse.sink_input_list():
                    props = dict(si.proplist)
                    if _is_internal_stream(props):
                        continue
                    current_name = sink_by_index.get(si.sink)
                    if is_easyeffects_sink(current_name):
                        continue
                    pid_str = props.get("application.process.id", "0")
                    try:
                        pid = int(pid_str)
                    except ValueError:
                        pid = 0
                    resolved = _resolve_stream_name(pid, props)

                    target_ch = self._config.find_channel_for_app(resolved)
                    # Ignore channels in hardware mode
                    if target_ch is not None and (target_ch not in active or self._config.get_channel_mode(target_ch) == "hardware"):
                        target_ch = None

                    if target_ch is not None and self._config.is_app_routing_paused(target_ch, resolved):
                        continue

                    if target_ch is None:
                        target_ch = next((i for i in active if "Other Apps" in self._config.get_app_names(i)),None)
                    if target_ch is None or (only_channel is not None and target_ch != only_channel):
                        continue
                    if si.sink != default_sink.index:
                        try:
                            pulse.sink_input_move(si.index, default_sink.index)
                        except pulsectl.PulseError:
                            logger.debug("Stream %d disappeared during routing", si.index)

        except pulsectl.PulseError as exc:
            logger.debug("App routing unavailable: %s", exc)

    @pyqtSlot(list)
    def apply_poti_volumes(self, volumes: list[float]) -> None:
        """
        Called when the Arduino pushed new raw hardware sliding values.
        Opens a single PulseAudio connection shared across all channels for the tick.
        """
        if self._config.input_mode == "midi_only":
            return

        # ADC frames contain every USB knob. Keep original hardware indices
        # when selecting the subset that actually controls a volume.
        levels = [(i, v) for i, v in enumerate(volumes[:self._config.hw_channel_count])
                  if not self._config.is_detented(i)]
        if not levels:
            return
        shared_pulse = self._get_vol_pulse()
        if shared_pulse is None:
            return
        try:
            for channel, volume in levels:
                # Auto-unmute if the hardware slider moves significantly (>5% since muted)
                with self._state_lock:
                    is_muted = self._channel_muted.get(channel, False)
                    muted_vol = self._muted_at_volume.get(channel, volume)
                if is_muted and abs(volume - muted_vol) > 0.05:
                    self.toggle_mute(channel)
                    with self._state_lock:
                        # Update reference so we don't spam toggle_mute
                        self._muted_at_volume[channel] = volume

                with self._state_lock:
                    self._poti_volumes[channel] = volume
                # The crossfader control channel's poti value drives the
                # crossfader position (handled in main.py), not a mix
                # volume — never forward it to hardware/apps.
                if self._is_crossfader_control_channel(channel):
                    continue

                self._update_thread_states()
                eff = self._effective_for_channel(channel, volume)
                mode = self._config.get_channel_mode(channel)
                if mode == "hardware":
                    hw_id = self._config.get_hardware_id(channel)
                    if hw_id and self._should_apply_volume("hardware", hw_id, eff):
                        self._apply_hardware_volume(hw_id, eff, pulse=shared_pulse)
                else:
                    app_names = self._config.get_app_names(channel)
                    for name in app_names:
                        if self._should_apply_volume("app", name, eff):
                            self._apply_volume_by_name(name, eff, pulse=shared_pulse)
        except pulsectl.PulseError as exc:
            logger.error("apply_poti_volumes: PulseAudio connection lost: %s", exc)
            try:
                self._vol_pulse.disconnect()
            except Exception:
                pass
            self._vol_pulse = None  # force reconnect on next tick
            self._last_applied_volumes.clear()

        self._update_thread_states()

    @pyqtSlot(list)
    def apply_midi_volumes(self, mappings: list[tuple[int, float]]) -> None:
        """
        Called when the MidiThread pushes new CC values.
        Args:
            mappings: list of (channel_index, volume)
        """
        mappings = [(i, v) for i, v in mappings
                    if 0 <= i < self._config.num_channels and not self._config.is_detented(i)]
        if not mappings:
            return
        shared_pulse = self._get_vol_pulse()
        if shared_pulse is None:
            return
        try:
            for channel, volume in mappings:
                # Auto-unmute if the MIDI CC moves significantly
                with self._state_lock:
                    is_muted = self._channel_muted.get(channel, False)
                    muted_vol = self._muted_at_volume.get(channel, volume)
                if is_muted and abs(volume - muted_vol) > 0.05:
                    self.toggle_mute(channel)
                    with self._state_lock:
                        self._muted_at_volume[channel] = volume

                with self._state_lock:
                    self._poti_volumes[channel] = volume
                # The crossfader control channel's CC value drives the
                # crossfader position (handled in main.py), not a mix
                # volume — never persist a fake base or forward to apps.
                if self._is_crossfader_control_channel(channel):
                    continue

                # Persist in-memory so the next startup seeds _poti_volumes
                # with the last-known MIDI position (saved to disk on stop()).
                self._config.set_channel_volume(channel, volume)

                self._update_thread_states()
                eff = self._effective_for_channel(channel, volume)
                mode = self._config.get_channel_mode(channel)
                if mode == "hardware":
                    hw_id = self._config.get_hardware_id(channel)
                    if hw_id and self._should_apply_volume("hardware", hw_id, eff):
                        self._apply_hardware_volume(hw_id, eff, pulse=shared_pulse)
                else:
                    app_names = self._config.get_app_names(channel)
                    for name in app_names:
                        if self._should_apply_volume("app", name, eff):
                            self._apply_volume_by_name(name, eff, pulse=shared_pulse)
        except pulsectl.PulseError as exc:
            try:
                self._vol_pulse.disconnect()
            except Exception:
                pass
            self._vol_pulse = None  # force reconnect on next tick
            self._last_applied_volumes.clear()
            logger.error("apply_midi_volumes: PulseAudio connection lost: %s", exc)

        self._update_thread_states()

    def set_channel_volume(self, channel_index: int, volume: float) -> None:
        """Called directly by the GUI slider to override volume."""
        if not 0 <= channel_index < self._config.num_channels or self._config.is_detented(channel_index):
            return

        # Persist for tray reopen / showEvent sync (GUI path used to skip this,
        # so faders jumped back to 100% while audio stayed correct — #36).
        self._config.set_channel_volume(channel_index, volume)

        with self._state_lock:
            self._poti_volumes[channel_index] = volume
            # Read muted state inside the same lock to avoid a TOCTOU race
            # with toggle_mute() called from the GUI or MIDI thread.
            is_muted = self._channel_muted.get(channel_index, False)

        # Publish the new base before the server reports the first stream
        # write in a group. Otherwise the listener may restore the previous level.
        self._update_thread_states()
        # GUI slide -> auto unmute
        if is_muted:
            self.toggle_mute(channel_index)

        eff = self._effective_for_channel(channel_index, volume)
        mode = self._config.get_channel_mode(channel_index)

        if mode == "hardware":
            hw_id = self._config.get_hardware_id(channel_index)
            if hw_id and self._should_apply_volume("hardware", hw_id, eff):
                self._apply_hardware_volume(hw_id, eff)
        else:
            app_names = self._config.get_app_names(channel_index)
            for name in app_names:
                if self._should_apply_volume("app", name, eff):
                    self._apply_volume_by_name(name, eff)

        self._update_thread_states()
        # GUI/base volume, not the crossfader-attenuated value — faders must
        # stay at the value the user set regardless of crossfader position.
        self.channel_volume_changed.emit(channel_index, volume)

    def reapply_all_channel_volumes(self) -> None:
        """Re-apply the effective (crossfader-adjusted) volume for every channel.

        Does not touch stored base volumes or emit channel_volume_changed —
        call this after a crossfader position/side/enabled change so the GUI
        faders stay put while the actual audio output gain updates.
        Always refreshes listener thread states so reconnect applies the new
        effective gains even when Pulse is temporarily unavailable.
        """
        self._update_thread_states()
        active = self._active_indices()
        if not active:
            return
        shared_pulse = self._get_vol_pulse()
        if shared_pulse is not None:
            try:
                for channel in active:
                    base = self._config.get_channel_volume(channel)
                    eff = self._effective_for_channel(channel, base)
                    mode = self._config.get_channel_mode(channel)
                    if mode == "hardware":
                        hw_id = self._config.get_hardware_id(channel)
                        if hw_id and self._should_apply_volume("hardware", hw_id, eff):
                            self._apply_hardware_volume(hw_id, eff, pulse=shared_pulse)
                    else:
                        app_names = self._config.get_app_names(channel)
                        for name in app_names:
                            if self._should_apply_volume("app", name, eff):
                                self._apply_volume_by_name(name, eff, pulse=shared_pulse)
            except pulsectl.PulseError as exc:
                logger.error("reapply_all_channel_volumes: PulseAudio connection lost: %s", exc)
        # Keep the listener's reconnect path in sync with the new effective gains.
        self._update_thread_states()

    def _get_all_assigned_apps(self) -> set[str]:
        """Return a set of all app names explicitly assigned to any fader."""
        assigned = set()
        for ch in self._active_indices():
            if self._config.get_channel_mode(ch) != "hardware":
                assigned.update(n.lower() for n in self._config.get_app_names(ch))
        assigned.discard("other apps")
        return assigned

    def _apply_volume_by_name(self, app_name: str, volume: float, pulse: pulsectl.Pulse | None = None) -> None:
        """
        Set the volume of all active streams matching app_name.
        Accepts an optional shared Pulse connection to avoid repeated reconnects.
        """

        def _do_apply(p: pulsectl.Pulse) -> None:
            other_apps_mode = app_name.lower() == "other apps"
            assigned_apps = self._get_all_assigned_apps() if other_apps_mode else set()

            for si in p.sink_input_list():
                props = dict(si.proplist)
                if _is_internal_stream(props):
                    continue

                pid_str = props.get("application.process.id", "0")
                try:
                    pid = int(pid_str)
                except ValueError:
                    pid = 0
                resolved = _resolve_stream_name(pid, props)

                if other_apps_mode:
                    if resolved.lower() not in assigned_apps:
                        p.volume_set_all_chans(si, volume)
                elif resolved.lower() == app_name.lower():
                    p.volume_set_all_chans(si, volume)

        try:
            if pulse is not None:
                _do_apply(pulse)
            else:
                with pulsectl.Pulse("nativmix-poti-apply") as p:
                    _do_apply(p)
        except pulsectl.PulseError as exc:
            logger.error("apply_volume_by_name('%s', %.2f) failed: %s", app_name, volume, exc)

    def _apply_mute_by_name(self, app_name: str, muted: bool, pulse: pulsectl.Pulse | None = None) -> None:
        """Set mute on all active streams matching app_name (including Other Apps)."""

        def _do_apply(p: pulsectl.Pulse) -> None:
            other_apps_mode = app_name.lower() == "other apps"
            assigned_apps = self._get_all_assigned_apps() if other_apps_mode else set()

            for si in p.sink_input_list():
                props = dict(si.proplist)
                if _is_internal_stream(props):
                    continue

                pid_str = props.get("application.process.id", "0")
                try:
                    pid = int(pid_str)
                except ValueError:
                    pid = 0
                resolved = _resolve_stream_name(pid, props)

                if other_apps_mode:
                    if resolved.lower() not in assigned_apps:
                        p.sink_input_mute(si.index, mute=muted)
                elif resolved.lower() == app_name.lower():
                    p.sink_input_mute(si.index, mute=muted)

        try:
            if pulse is not None:
                _do_apply(pulse)
            else:
                with pulsectl.Pulse("nativmix-mute-apply") as p:
                    _do_apply(p)
        except pulsectl.PulseError as exc:
            logger.error("apply_mute_by_name('%s', %s) failed: %s", app_name, muted, exc)

    def _apply_hardware_volume(
        self,
        hw_id: str,
        volume: float,
        pulse: pulsectl.Pulse | None = None,
    ) -> None:
        """Apply hardware volume directly to a specific sink or source."""

        def _do_apply(p: pulsectl.Pulse) -> None:
            parts = hw_id.split(":", 1)
            if len(parts) != 2:
                return
            kind, name = parts

            if kind == "sink":
                dev = p.get_sink_by_name(name)
                p.volume_set_all_chans(dev, volume)
            elif kind == "source":
                dev = p.get_source_by_name(name)
                p.volume_set_all_chans(dev, volume)

        try:
            if pulse is not None:
                _do_apply(pulse)
            else:
                with pulsectl.Pulse("nativmix-hw-vol") as p:
                    _do_apply(p)
        except pulsectl.PulseError as exc:
            logger.error("Failed to apply hardware volume to %s: %s", hw_id, exc)

    def is_channel_muted(self, channel_index: int) -> bool:
        """Return True if the mixer channel is currently muted."""
        if not 0 <= channel_index < self._config.num_channels or self._config.is_detented(channel_index):
            return False
        with self._state_lock:
            return bool(self._channel_muted.get(channel_index, False))

    def toggle_mute(self, channel_index: int) -> None:
        """
        Toggle the mute state of an entire channel (all apps assigned to it).
        Called by the CLI IPC server.
        """
        if channel_index < 0 or channel_index >= self._config.num_channels:
            logger.warning("toggle_mute requested for invalid channel %d", channel_index)
            return
        if self._config.is_detented(channel_index):
            return

        with self._state_lock:
            is_currently_muted = self._channel_muted.get(channel_index, False)
            new_mute_state = not is_currently_muted
            self._channel_muted[channel_index] = new_mute_state
            if new_mute_state:
                self._muted_at_volume[channel_index] = self._poti_volumes.get(channel_index, 0.0)

        logger.debug("IPC: Toggling mute for channel %d -> %s", channel_index, new_mute_state)

        self.mute_state_changed.emit(channel_index, new_mute_state)
        self._update_thread_states()

        mode = self._config.get_channel_mode(channel_index)
        if mode == "hardware":
            hw_id = self._config.get_hardware_id(channel_index)
            if hw_id:
                try:
                    parts = hw_id.split(":", 1)
                    if len(parts) == 2:
                        kind, name = parts
                        with pulsectl.Pulse("nativmix-ipc-mute") as pulse:
                            if kind == "sink":
                                dev = pulse.get_sink_by_name(name)
                                pulse.mute(dev, new_mute_state)
                            elif kind == "source":
                                dev = pulse.get_source_by_name(name)
                                pulse.mute(dev, new_mute_state)
                except pulsectl.PulseError as exc:
                    logger.error("toggle_mute for HW %s failed: %s", hw_id, exc)
            return

        app_names = [n.lower() for n in self._config.get_app_names(channel_index)]
        if not app_names:
            return

        # Find all currently active streams that map to those apps and mute them
        try:
            with pulsectl.Pulse("nativmix-ipc-mute") as pulse:
                other_apps_mode = "other apps" in app_names
                assigned_apps = self._get_all_assigned_apps() if other_apps_mode else set()

                for si in pulse.sink_input_list():
                    props = dict(si.proplist)
                    if _is_internal_stream(props):
                        continue
                    pid_str = props.get("application.process.id", "0")
                    try:
                        pid = int(pid_str)
                    except ValueError:
                        pid = 0
                    resolved = _resolve_stream_name(pid, props)

                    if other_apps_mode:
                        if resolved.lower() not in assigned_apps:
                            pulse.sink_input_mute(si.index, mute=new_mute_state)
                    elif resolved.lower() in app_names:
                        pulse.sink_input_mute(si.index, mute=new_mute_state)
        except pulsectl.PulseError as exc:
            logger.error("toggle_mute for channel %d failed: %s", channel_index, exc)

    @staticmethod
    def _collect_real_sinks(pulse) -> list[tuple[str, str]]:
        sinks: list[tuple[str, str]] = []
        for s in pulse.sink_list():
            name = str(getattr(s, "name", "") or "")
            low = name.lower()
            if "dummy" in low or low in ("auto_null", "null"):
                continue
            desc = str(getattr(s, "description", None) or name)
            sinks.append((desc, name))
        return sinks

    def get_real_sinks(self) -> list[tuple[str, str]]:
        """Return (description, name) for real sinks — short-lived Pulse only.

        Intentionally does **not** reuse ``_vol_pulse`` so refreshing the device list
        cannot disconnect or block the volume-ops client on the GUI thread.
        """
        try:
            with pulsectl.Pulse("nativmix-getsinks") as pulse:
                sinks = self._collect_real_sinks(pulse)
            if not sinks:
                logger.warning("get_real_sinks: Pulse connected but sink list empty after filters")
            else:
                logger.debug("get_real_sinks: %d sinks", len(sinks))
            return sinks
        except pulsectl.PulseError as exc:
            logger.error("Failed to get real sinks: %s", exc)
            return []

    def get_real_sources(self) -> list[tuple[str, str]]:
        """Return a list of (description, name) of all real hardware sources (Inputs)."""
        sources: list[tuple[str, str]] = []
        try:
            with pulsectl.Pulse("nativmix-getsources") as pulse:
                for s in pulse.source_list():
                    # PipeWire monitors are Sources for Outputs — filter them out,
                    # keep only physical inputs for flexibility.
                    if "monitor" in s.name.lower():
                        continue
                    desc = s.description or s.name
                    sources.append((desc, s.name))
        except pulsectl.PulseError as exc:
            logger.error("Failed to get real sources: %s", exc)
        return sources
