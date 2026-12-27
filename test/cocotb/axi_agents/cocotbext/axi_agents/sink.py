"""Generic ready/valid sink behavior for AXI channels."""

from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge

from .timing import AxiTiming


class AxiSink:
    """Receive one channel payload, optionally applying ready backpressure."""

    def __init__(self, channel, clock, timing=None):
        self.channel = channel
        self.clock = clock
        self.timing = timing if timing is not None else AxiTiming()

    async def receive(self):
        """Accept one transfer and return its bound payload fields as integers."""
        self.channel.ready.value = 0
        stall = self.timing.ready_stall(self.channel.channel_name)
        for _ in range(stall):
            await RisingEdge(self.clock)

        await FallingEdge(self.clock)
        self.channel.ready.value = 1

        while True:
            await RisingEdge(self.clock)
            await ReadOnly()
            if int(self.channel.valid.value):
                payload = {
                    field: int(signal.value)
                    for field, signal in self.channel.payload.items()
                    if signal is not None
                }
                await FallingEdge(self.clock)
                self.channel.ready.value = 0
                return payload
