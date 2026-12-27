"""Generic ready/valid source behavior for AXI channels."""

from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge

from .timing import AxiTiming


class AxiSource:
    """Drive one channel and wait for its ready/valid transfer.

    A source can insert a gap before offering a transfer. Once it asserts
    ``VALID``, it holds ``VALID`` and the payload until the transfer occurs.
    """

    def __init__(self, channel, clock, timing=None):
        self.channel = channel
        self.clock = clock
        self.timing = timing if timing is not None else AxiTiming()

    async def send(self, payload):
        """Drive one payload dictionary and return after its handshake."""
        payload = self._validate_payload(payload)

        self.channel.valid.value = 0
        for _ in range(self.timing.valid_gap(self.channel.channel_name)):
            await RisingEdge(self.clock)

        await FallingEdge(self.clock)
        for field, signal in self.channel.payload.items():
            if signal is not None:
                signal.value = payload.get(field, 0)
        self.channel.valid.value = 1

        while True:
            await RisingEdge(self.clock)
            await ReadOnly()
            if int(self.channel.ready.value):
                await FallingEdge(self.clock)
                self.channel.valid.value = 0
                return

    def _validate_payload(self, payload):
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")

        fields = set(self.channel.payload)
        unknown = set(payload) - fields
        if unknown:
            raise ValueError(f"Unknown {self.channel.channel_name} fields: {unknown}")

        unbound = {field for field in payload if self.channel.payload[field] is None}
        if unbound:
            raise ValueError(f"Payload fields have no bound signal: {unbound}")

        missing = set(self.channel.required_fields) - set(payload)
        if missing:
            raise ValueError(f"Missing {self.channel.channel_name} fields: {missing}")

        return payload
