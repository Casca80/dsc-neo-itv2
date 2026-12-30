"""Plain-text summaries of the latest arm/disarm and the latest zone alarm.

Local addition. The coordinator reports what the panel says; this module
turns it into one finished sentence per event, so a notification only has to
forward the sensor state. No codes are handled or stored here.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import datetime as _dt
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .dsc_itv2.enums import ArmingMode
from .zone_definitions import ZoneDefinition, is_fire_zone

if TYPE_CHECKING:
    from .coordinator import DscNeoCoordinator

SIGNAL_ACTIVITY = f"{DOMAIN}_activity"
DEFAULT_TITLE = "DSC Neo"
MAX_STATE = 255          # Home Assistant's limit for a state

SETTLE = 2.0             # the panel sends arming and exit delay as separate messages
COMMAND_WINDOW = 15.0    # a reply within this time belongs to our own command
DUPLICATE_WINDOW = 10.0
ALARM_SETTLE = 0.5       # gather zones reported in the same burst
ALARM_UNKNOWN = 6.0      # then report the alarm even if no zone was named

HOME_MODES = {int(ArmingMode.StayArm), int(ArmingMode.StayArmWithNoEntryDelay), int(ArmingMode.InstantStayArm)}
NIGHT_MODES = {int(ArmingMode.NightArm), int(ArmingMode.NightArmWithNoEntryDelay)}
KINDS = {
    ZoneDefinition.Gas24Hour: "GASLARM", ZoneDefinition.CO24Hour: "KOLOXIDLARM",
    ZoneDefinition.Holdup24Hour: "ÖVERFALLSLARM", ZoneDefinition.Panic24Hour: "ÖVERFALLSLARM",
    ZoneDefinition.Medical24Hour: "NÖDLARM", ZoneDefinition.Emergency24Hour: "NÖDLARM",
    ZoneDefinition.Sprinkler24Hour: "VATTENLARM", ZoneDefinition.Flood24Hour: "VATTENLARM",
    ZoneDefinition.Heat24Hour: "TEMPERATURLARM", ZoneDefinition.HighTemperature24Hour: "TEMPERATURLARM",
    ZoneDefinition.LowTemperature24Hour: "TEMPERATURLARM",
    ZoneDefinition.LatchingTamper24Hour: "SABOTAGELARM", ZoneDefinition.NonLatchingTamper24Hour: "SABOTAGELARM",
}


@dataclass
class Record:
    """One finished sentence and its parts."""
    text: str
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass
class _Pending:
    mode: int
    user: int
    method: int
    via_ha: bool
    when: _dt.datetime
    timer: asyncio.TimerHandle | None = None


@dataclass
class _Episode:
    zones: list[int] = field(default_factory=list)
    reported: tuple[int, ...] | None = None
    timer: asyncio.TimerHandle | None = None


class ActivityTracker:
    def __init__(self, coordinator: DscNeoCoordinator) -> None:
        self._c = coordinator
        self.last_arming: Record | None = None
        self.last_alarm: Record | None = None
        self.user_labels: dict[int, str] = {}
        self._commands: dict[tuple[int, bool], float] = {}
        self._pending: dict[int, _Pending] = {}
        self._committed: dict[int, tuple[str, float]] = {}
        # Kept across reconnects, so an ongoing alarm is reported only once.
        self._episodes: dict[int, _Episode] = {}

    # ---- shared parts ----

    @property
    def instance(self) -> str:
        """Name of this installation: the entry's title, once it has been renamed."""
        entry = self._c.hass.config_entries.async_get_entry(self._c.entry_id)
        title = (getattr(entry, "title", "") or "").strip()
        if title and not title.startswith(DEFAULT_TITLE):
            return title
        return self._c.hass.config.location_name

    def _area(self, partition: int) -> str:
        return self._c.partition_labels.get(partition) or f"Område {partition}"

    def _zone(self, zone: int) -> str:
        return self._c.zone_labels.get(zone) or "Sektion"

    def _later(self, delay: float, func, *args) -> asyncio.TimerHandle:
        return self._c.hass.loop.call_later(delay, func, *args)

    def _publish(self) -> None:
        async_dispatcher_send(self._c.hass, f"{SIGNAL_ACTIVITY}_{self._c.entry_id}")

    @callback
    def stop(self) -> None:
        for item in (*self._pending.values(), *self._episodes.values()):
            if item.timer:
                item.timer.cancel()
        self._pending.clear()

    # ---- arming and disarming ----

    @callback
    def command_sent(self, partition: int, arm: bool) -> None:
        self._commands[(partition, arm)] = time.monotonic()

    @callback
    def trial_command_failed(self, partition: int, arm: bool) -> None:
        """A correlated rejection must not label a later physical action as HA."""
        self._commands.pop((partition, arm), None)

    def _own_command(self, partition: int, arm: bool) -> bool:
        sent = self._commands.get((partition, arm))
        return sent is not None and time.monotonic() - sent <= COMMAND_WINDOW

    @callback
    def arm_disarm(self, partition: int, mode: int, user: int, method: int) -> None:
        pending = self._pending.get(partition)
        if mode == int(ArmingMode.Disarm):
            if pending:
                pending.timer.cancel()
                del self._pending[partition]
            last = self._committed.get(partition)
            if not pending and last and last[0] == "disarm" and time.monotonic() - last[1] < DUPLICATE_WINDOW:
                return
            self._commit_arming(partition, _Pending(mode, user, method, self._own_command(partition, False), dt_util.now()))
            return
        if pending is None:
            last = self._committed.get(partition)
            if last and last[0] == self._mode_name(mode):
                return  # repeated notice about a state already reported
            pending = _Pending(mode, user, method, self._own_command(partition, True), dt_util.now())
            self._pending[partition] = pending
        else:
            # At the end of the exit delay the panel sends the final mode.
            pending.mode = mode
            pending.user = user or pending.user
            pending.method = method or pending.method
        self._schedule_arming(partition)

    @callback
    def exit_delay_changed(self, partition: int) -> None:
        if partition in self._pending:
            self._schedule_arming(partition)

    def _schedule_arming(self, partition: int) -> None:
        pending, part = self._pending[partition], self._c.partitions.get(partition)
        if pending.timer:
            pending.timer.cancel()
        # The text waits for the exit delay, since stay can become away while it runs.
        delay = part.exit_delay_seconds + 10 if part and part.is_exit_delay else SETTLE
        pending.timer = self._later(delay, self._arming_done, partition)

    @callback
    def _arming_done(self, partition: int) -> None:
        pending = self._pending.pop(partition, None)
        if pending:
            if pending.mode == int(ArmingMode.UserArm):
                # The trial's UserArm request is not a final mode. Do not send
                # a misleading away notification if the panel never confirmed
                # whether it chose Stay or Away.
                part = self._c.partitions.get(partition)
                if (not part or not part.status_received or not part.is_armed
                        or part.is_exit_delay
                        or part.arming_mode not in (int(ArmingMode.StayArm), int(ArmingMode.AwayArm))):
                    return
                pending.mode = part.arming_mode
            pending.when = dt_util.now()
            self._commit_arming(partition, pending)

    @staticmethod
    def _mode_name(mode: int) -> str:
        if mode == int(ArmingMode.Disarm):
            return "disarm"
        return "home" if mode in HOME_MODES else "night" if mode in NIGHT_MODES else "away"

    def _commit_arming(self, partition: int, p: _Pending) -> None:
        name = self._mode_name(p.mode)
        verb = {"disarm": "frånkopplat", "home": "tillkopplat (skalskydd)",
                "night": "tillkopplat (natt)", "away": "tillkopplat"}[name]
        label = self.user_labels.get(p.user, "") if p.user else ""
        who = f" av {label} (användare {p.user})" if label else f" av användare {p.user}" if p.user else ""
        if p.via_ha:
            who += " via Home Assistant"
        area, instance = self._area(partition), self.instance
        tail = f"{who} kl." if who else ", användare okänd, kl."
        self._committed[partition] = (name, time.monotonic())
        self.last_arming = Record(
            f"{instance}: {area} {verb}{tail} {p.when:%H:%M}"[:MAX_STATE],
            {
                "instans": instance, "omrade": area, "omrade_nummer": partition,
                "handelse": "frånkopplat" if name == "disarm" else "tillkopplat",
                "lage": {"disarm": None, "home": "skalskydd", "night": "natt", "away": "helt"}[name],
                "anvandare": label or None, "anvandarnummer": p.user or None,
                "via_home_assistant": p.via_ha, "tid": p.when.isoformat(timespec="seconds"),
            },
        )
        self._publish()

    # ---- zone alarms ----

    @callback
    def status_changed(self) -> None:
        """Called after every partition or zone status from the panel."""
        for number, part in self._c.partitions.items():
            episode = self._episodes.get(number)
            if not part.is_in_alarm:
                # Only a status that really came from the panel ends an alarm.
                if episode and part.status_received:
                    if episode.timer:
                        episode.timer.cancel()
                        if episode.reported is None:
                            self._commit_alarm(number, episode)
                    del self._episodes[number]
                    if self.last_alarm and self.last_alarm.attributes["omrade_nummer"] == number:
                        self.last_alarm.attributes["pagar"] = False
                        self._publish()
                continue
            if episode is None:
                episode = self._episodes[number] = _Episode()
                episode.timer = self._later(ALARM_UNKNOWN, self._alarm_due, number)
                self._c.request_status()  # ask which zones
            new = [z for z in sorted(self._c.zones_for_partition(number))
                   if z in self._c.zones and self._c.zones[z].is_alarm and z not in episode.zones]
            if new:
                episode.zones += new
                if episode.timer:
                    episode.timer.cancel()
                episode.timer = self._later(ALARM_SETTLE, self._alarm_due, number)

    @callback
    def _alarm_due(self, partition: int) -> None:
        episode = self._episodes.get(partition)
        if episode:
            episode.timer = None
            if episode.reported != tuple(episode.zones):
                self._commit_alarm(partition, episode)

    def _commit_alarm(self, partition: int, episode: _Episode) -> None:
        episode.reported = tuple(episode.zones)
        zones, now = episode.zones, dt_util.now()
        definitions = [self._c.zone_definitions.get(z, 0) for z in zones]
        if any(is_fire_zone(d) for d in definitions):
            kind = "BRAND"
        else:
            kind = next((KINDS[d] for d in definitions if d in KINDS), "INBROTT" if zones else "LARM")
        if len(zones) == 1:
            what = f"{self._zone(zones[0])} (sektion {zones[0]})"
        elif zones:
            what = ", ".join(f"{self._zone(z)} ({z})" for z in zones)
        else:
            what = "panelen angav ingen sektion"
            still_open = [z for z in sorted(self._c.zones_for_partition(partition))
                          if z in self._c.zones and self._c.zones[z].is_open]
            if still_open:
                what += ", öppna: " + ", ".join(f"{self._zone(z)} ({z})" for z in still_open)
        area, instance, tail = self._area(partition), self.instance, f" kl. {now:%H:%M}"
        head = f"{instance}: {kind} {area}: "
        room = MAX_STATE - len(head) - len(tail)
        if len(what) > room:
            what = what[: room - 1] + "…"
        self.last_alarm = Record(
            head + what + tail,
            {
                "instans": instance, "omrade": area, "omrade_nummer": partition, "typ": kind,
                "sektioner": [{"nummer": z, "namn": self._zone(z)} for z in zones],
                "pagar": True, "tid": now.isoformat(timespec="seconds"),
            },
        )
        self._publish()
