"""Private supervised keypad trial. No automatic retries or stored access codes."""
from __future__ import annotations

import asyncio
import logging

from .dsc_itv2.enums import ArmingMode, CommandResponseCode
from .dsc_itv2.messages import CommandResponse, CommandError, PartitionArm, PartitionDisarm, ModuleControlPartitionQuickExit

_LOGGER = logging.getLogger(__name__)


class KeypadTrial:
    def __init__(self, coordinator):
        self.coordinator = coordinator
        self.lock = asyncio.Lock()
        # The existing integration sends sequence zero for regular commands.
        # Reserve non-zero sequences for this trial, never reuse in a trial run.
        self.sequence = 127
        self.pending = None

    def response(self, msg):
        current = self.pending
        if current is None:
            return False
        sequence, command, future = current
        if isinstance(msg, CommandResponse) and msg.command_sequence == sequence:
            if not future.done():
                future.set_result(msg.response_code)
            return True
        if isinstance(msg, CommandError) and msg.nack_command == command:
            # CommandError has no command sequence. Do not equate an
            # uncorrelated NACK with proof of a wrong code for this request.
            _LOGGER.warning("Keypad trial: unsequenced NACK command=%d reason=%d; outcome unknown",
                            msg.nack_command, msg.nack_code)
        return False

    def validate(self, partitions, mode):
        if mode not in ("arm", "disarm", "exit", "quick"):
            raise RuntimeError("Invalid trial mode")
        if not partitions or len(partitions) != len(set(partitions)):
            raise RuntimeError("Select distinct panel areas")
        for number in partitions:
            part = self.coordinator.partitions.get(number)
            if (part is None or not part.status_received or part.is_programming_mode
                    or not self.coordinator.is_partition_enabled(number)):
                raise RuntimeError("Panel area status unavailable; check keypad")
            # Refuse mixed global toggles. Direction must match the verified
            # state at the backend, not just the browser's last known state.
            active = part.is_armed or part.is_exit_delay or part.is_entry_delay or part.is_in_alarm
            if mode in ("arm", "quick") and (active or not part.is_ready):
                raise RuntimeError("Panel area not disarmed and ready")
            if mode == "disarm" and not active:
                raise RuntimeError("Panel area is already disarmed; try again")
            if mode == "exit" and (not part.is_armed or part.is_exit_delay or part.is_entry_delay
                                   or part.is_in_alarm or part.is_quick_exit):
                raise RuntimeError("Quick Exit not available in current status")

    async def execute(self, partitions, mode, code=""):
        # "quick" mirrors [*][0] on a disarmed area: it can only arm, and the panel
        # itself must allow it (section [015] option 4).
        if mode not in ("exit", "quick") and not (isinstance(code, str) and code.isascii() and code.isdigit() and len(code) == 4):
            raise RuntimeError("Four-digit user code required")
        if mode in ("exit", "quick") and code:
            raise RuntimeError("Quick keys do not use a code")
        if self.lock.locked():
            raise RuntimeError("Another keypad request is in progress")
        async with self.lock:
            self.validate(partitions, mode)
            conn = self.coordinator._require_connected()
            for area in partitions:
                self.validate([area], mode)
                if self.coordinator._require_connected() is not conn:
                    raise RuntimeError("Connection changed; check all areas")
                if self.sequence >= 255:
                    raise RuntimeError("Trial command sequence limit reached; restart test session")
                self.sequence += 1
                sequence = self.sequence
                if mode in ("arm", "quick"):
                    arm_mode = ArmingMode.QuickArm if mode == "quick" else ArmingMode.UserArm
                    msg = PartitionArm(command_sequence=sequence, partition=area,
                                       arm_mode=int(arm_mode), access_code=code)
                    self.coordinator.activity.command_sent(area, arm=True)
                elif mode == "disarm":
                    msg = PartitionDisarm(command_sequence=sequence, partition=area, access_code=code)
                    self.coordinator.activity.command_sent(area, arm=False)
                else:
                    msg = ModuleControlPartitionQuickExit(command_sequence=sequence, partition=area)
                future = asyncio.get_running_loop().create_future()
                self.pending = (sequence, int(msg.COMMAND), future)
                try:
                    await conn.send_message(msg)
                    result = await asyncio.wait_for(future, timeout=5)
                except TimeoutError:
                    raise RuntimeError("No matching panel response; check physical keypad, do not retry automatically") from None
                finally:
                    self.pending = None
                _LOGGER.info("Keypad trial: area=%d mode=%s sequence=%d response=%d", area, mode, sequence, result)
                if result != int(CommandResponseCode.Success):
                    if mode != "exit":
                        self.coordinator.activity.trial_command_failed(area, arm=(mode != "disarm"))
                    if result == int(CommandResponseCode.InvalidAccessCode):
                        raise RuntimeError("Wrong code")
                    raise RuntimeError(f"Panel rejected the command (response {result}); check all areas")
                self.coordinator.request_status()
