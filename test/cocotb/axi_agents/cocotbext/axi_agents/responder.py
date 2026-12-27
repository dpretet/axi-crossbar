"""Memory-backed AXI target responder."""

import builtins

import cocotb
from cocotb.queue import Queue

from .burst import get_transfers
from .bus import AxiBus
from .memory import AxiMemory
from .sink import AxiSink
from .source import AxiSource
from .timing import AxiTiming


class AxiResponder:
    """Respond to AXI requests using a private sparse byte memory.

    Call :meth:`start` after reset to launch the channel workers, and
    :meth:`stop` when the test is finished. Each instance has independent
    memory unless a shared ``memory`` object is explicitly supplied.
    """

    def __init__(self, dut, prefix, memory=None):
        self.bus = AxiBus.bind(dut, prefix)
        if self.bus.clock is None:
            raise AttributeError(f"AXI clock is missing for prefix: {prefix}")

        self.clock = self.bus.clock
        self.memory = memory if memory is not None else AxiMemory()
        data_width = builtins.len(self.bus.write.w.payload["data"])
        if data_width % 8:
            raise ValueError("AXI data width must be a whole number of bytes")
        self.bus_bytes = data_width // 8
        self.timing = AxiTiming()
        self.bresp = 0
        self.rresp = 0

        self._aw_sink = AxiSink(self.bus.write.aw, self.clock, self.timing)
        self._w_sink = AxiSink(self.bus.write.w, self.clock, self.timing)
        self._b_source = AxiSource(self.bus.write.b, self.clock, self.timing)
        self._ar_sink = AxiSink(self.bus.read.ar, self.clock, self.timing)
        self._r_source = AxiSource(self.bus.read.r, self.clock, self.timing)

        self._aw_queue = Queue()
        self._w_queue = Queue()
        self._ar_queue = Queue()
        self._tasks = []
        self._started = False

    def configure_timing(
        self,
        seed=0,
        valid_gap_max=None,
        ready_stall_max=None,
    ):
        """Set reproducible per-channel pacing before starting the workers."""
        if self._started:
            raise RuntimeError("configure timing before starting the responder")
        self.timing = AxiTiming(seed, valid_gap_max, ready_stall_max)
        for endpoint in (
            self._aw_sink,
            self._w_sink,
            self._b_source,
            self._ar_sink,
            self._r_source,
        ):
            endpoint.timing = self.timing

    def configure_responses(self, bresp=0, rresp=0):
        """Set fixed 2-bit response codes; memory access remains active."""
        if self._started:
            raise RuntimeError("configure responses before starting the responder")
        self.bresp = self._validate_response("bresp", bresp)
        self.rresp = self._validate_response("rresp", rresp)

    def start(self):
        """Start the independent address, data, and response workers."""
        if self._started:
            raise RuntimeError("responder workers have already been started")
        self._started = True
        self._tasks = [
            cocotb.start_soon(self._capture_aw()),
            cocotb.start_soon(self._capture_w()),
            cocotb.start_soon(self._respond_writes()),
            cocotb.start_soon(self._capture_ar()),
            cocotb.start_soon(self._respond_reads()),
        ]
        return tuple(self._tasks)

    def stop(self):
        """Cancel the workers started by :meth:`start`."""
        for task in self._tasks:
            if not task.done():
                task.cancel()
        self._tasks = []

    async def _capture_aw(self):
        while True:
            await self._aw_queue.put(await self._aw_sink.receive())

    async def _capture_w(self):
        while True:
            await self._w_queue.put(await self._w_sink.receive())

    async def _capture_ar(self):
        while True:
            await self._ar_queue.put(await self._ar_sink.receive())

    async def _respond_writes(self):
        while True:
            address = await self._aw_queue.get()
            transfers = get_transfers(
                address["addr"],
                address["len"],
                address["size"],
                address["burst"],
                self.bus_bytes,
            )
            for index, transfer in enumerate(transfers):
                beat = await self._w_queue.get()
                expected_last = int(index == len(transfers) - 1)
                if beat["last"] != expected_last:
                    raise ValueError("WLAST does not match AWLEN")
                if beat["strb"] & ~transfer.strobe_mask:
                    raise ValueError("WSTRB enables byte lanes outside the transfer")
                self._write_beat(transfer.address, beat)

            await self._b_source.send({
                "id": address["id"],
                "resp": self.bresp,
            })

    async def _respond_reads(self):
        while True:
            address = await self._ar_queue.get()
            transfers = get_transfers(
                address["addr"],
                address["len"],
                address["size"],
                address["burst"],
                self.bus_bytes,
            )
            for index, transfer in enumerate(transfers):
                await self._r_source.send({
                    "id": address["id"],
                    "data": self._read_beat(transfer.address, transfer),
                    "resp": self.rresp,
                    "last": int(index == len(transfers) - 1),
                })

    def _write_beat(self, address, beat):
        bus_base = address - address % self.bus_bytes
        for lane in range(self.bus_bytes):
            if beat["strb"] & (1 << lane):
                value = (beat["data"] >> (8 * lane)) & 0xFF
                self.memory.write_byte(bus_base + lane, value)

    def _read_beat(self, address, transfer):
        bus_base = address - address % self.bus_bytes
        data = 0
        for lane in range(transfer.lower_lane, transfer.upper_lane + 1):
            value = self.memory.read_byte(bus_base + lane)
            data |= value << (8 * lane)
        return data

    @staticmethod
    def _validate_response(name, response):
        if type(response) is not int or not 0 <= response <= 3:
            raise ValueError(f"{name} must be a 2-bit AXI response code")
        return response
