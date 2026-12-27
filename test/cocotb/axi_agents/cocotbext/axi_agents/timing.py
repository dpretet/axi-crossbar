"""Reproducible per-channel pacing controls."""

import hashlib
import random
from collections.abc import Mapping

_CHANNELS = frozenset(("aw", "w", "b", "ar", "r"))


class AxiTiming:
    """Choose reproducible valid gaps and ready stalls for one agent.

    Limits are mappings from channel names (``aw``, ``w``, ``b``, ``ar``,
    ``r``) to maximum cycle counts. Each delay is drawn uniformly from zero
    through its limit. Unspecified channels, and limits of zero, add no delay.
    """

    def __init__(self, seed=0, valid_gap_max=None, ready_stall_max=None):
        if type(seed) is not int:
            raise TypeError("seed must be an integer")

        self.seed = seed
        self.valid_gap_max = self._validate_limits(
            "valid_gap_max", valid_gap_max
        )
        self.ready_stall_max = self._validate_limits(
            "ready_stall_max", ready_stall_max
        )
        self._random_streams = {}

    @staticmethod
    def _validate_limits(name, limits):
        if limits is None:
            return {}
        if not isinstance(limits, Mapping):
            raise TypeError(f"{name} must be a mapping of channel names to limits")

        validated = {}
        for channel, maximum in limits.items():
            if not isinstance(channel, str):
                raise TypeError(f"{name} channel names must be strings")

            channel = channel.casefold()
            if channel not in _CHANNELS:
                raise ValueError(f"Unknown AXI channel in {name}: {channel}")
            if channel in validated:
                raise ValueError(f"Duplicate AXI channel in {name}: {channel}")
            if type(maximum) is not int:
                raise TypeError(f"{name}[{channel!r}] must be an integer")
            if maximum < 0:
                raise ValueError(f"{name}[{channel!r}] cannot be negative")

            validated[channel] = maximum

        return validated

    def valid_gap(self, channel):
        """Return the next source-side gap, in cycles, for one channel."""
        return self._draw("valid_gap", channel, self.valid_gap_max)

    def ready_stall(self, channel):
        """Return the next sink-side stall, in cycles, for one channel."""
        return self._draw("ready_stall", channel, self.ready_stall_max)

    def _draw(self, kind, channel, limits):
        channel = channel.casefold()
        if channel not in _CHANNELS:
            raise ValueError(f"Unknown AXI channel: {channel}")

        maximum = limits.get(channel, 0)
        if maximum == 0:
            return 0

        stream_key = (kind, channel)
        if stream_key not in self._random_streams:
            material = f"{self.seed}:{kind}:{channel}".encode("ascii")
            stream_seed = int.from_bytes(hashlib.sha256(material).digest(), "big")
            self._random_streams[stream_key] = random.Random(stream_seed)

        return self._random_streams[stream_key].randint(0, maximum)
