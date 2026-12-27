"""Low-level AXI initiator transaction helper."""

import builtins

import cocotb
from cocotb.triggers import Lock

from .burst import get_transfers
from .bus import AxiBus
from .sink import AxiSink
from .source import AxiSource
from .timing import AxiTiming
from .transactions import AxiReadBeat, AxiWriteResponse


class AxiMaster:
    """Issue reads and writes on one AXI initiator interface.

    One read and one write can be active concurrently. Additional operations
    of the same type wait for the active operation to complete.
    """

    def __init__(self, dut, prefix):
        self.bus = AxiBus.bind(dut, prefix)
        if self.bus.clock is None:
            raise AttributeError(f"AXI clock is missing for prefix: {prefix}")

        self.clock = self.bus.clock
        data_width = builtins.len(self.bus.write.w.payload["data"])
        if data_width % 8:
            raise ValueError("AXI data width must be a whole number of bytes")
        self.bus_bytes = data_width // 8
        self.timing = AxiTiming()

        self._aw_source = AxiSource(self.bus.write.aw, self.clock, self.timing)
        self._w_source = AxiSource(self.bus.write.w, self.clock, self.timing)
        self._b_sink = AxiSink(self.bus.write.b, self.clock, self.timing)
        self._ar_source = AxiSource(self.bus.read.ar, self.clock, self.timing)
        self._r_sink = AxiSink(self.bus.read.r, self.clock, self.timing)

        self._read_lock = Lock()
        self._write_lock = Lock()

    def configure_timing(
        self,
        seed=0,
        valid_gap_max=None,
        ready_stall_max=None,
    ):
        """Set reproducible per-channel pacing before starting transactions."""
        self.timing = AxiTiming(seed, valid_gap_max, ready_stall_max)
        for endpoint in (
            self._aw_source,
            self._w_source,
            self._b_sink,
            self._ar_source,
            self._r_sink,
        ):
            endpoint.timing = self.timing

    async def read(
        self,
        *,
        addr,
        len,
        size,
        burst,
        id,
        lock=0,
        cache=0,
        prot=0,
        qos=0,
        region=0,
        user=0,
    ):
        """Issue one read burst and return every accepted R-channel beat.

        ``len`` and ``size`` are raw AXI ARLEN and ARSIZE values. The response
        contains ``len + 1`` beats.
        """
        self._validate_length(len)
        get_transfers(addr, len, size, burst, self.bus_bytes)

        address = {
            "id": id,
            "addr": addr,
            "len": len,
            "size": size,
            "burst": burst,
            "lock": lock,
            "cache": cache,
            "prot": prot,
            "qos": qos,
            "region": region,
        }
        self._add_user(self.bus.read.ar, address, user)

        async with self._read_lock:
            await self._ar_source.send(address)
            beats = []
            for _ in range(len + 1):
                response = await self._r_sink.receive()
                beats.append(AxiReadBeat(
                    id=response["id"],
                    data=response["data"],
                    resp=response["resp"],
                    last=response["last"],
                    user=response.get("user"),
                ))
            return tuple(beats)

    async def write(
        self,
        *,
        addr,
        len,
        size,
        burst,
        id,
        data,
        strb=(),
        lock=0,
        cache=0,
        prot=0,
        qos=0,
        region=0,
        user=0,
        wuser=None,
    ):
        """Issue one write burst and return its accepted B-channel response.

        ``len`` and ``size`` are raw AXI AWLEN and AWSIZE values. ``data`` and
        non-empty ``strb`` sequences contain one entry per beat, so each must
        contain ``len + 1`` entries. Empty ``strb`` selects every byte lane.
        The helper generates WLAST on the final beat.
        """
        self._validate_length(len)
        beat_count = len + 1
        self._validate_beats("data", data, beat_count)
        transfers = get_transfers(addr, len, size, burst, self.bus_bytes)
        if not strb:
            strb = [transfer.strobe_mask for transfer in transfers]
        else:
            self._validate_beats("strb", strb, beat_count)
            self._validate_strobes(strb, transfers)
        if wuser is not None:
            self._validate_beats("wuser", wuser, beat_count)

        address = {
            "id": id,
            "addr": addr,
            "len": len,
            "size": size,
            "burst": burst,
            "lock": lock,
            "cache": cache,
            "prot": prot,
            "qos": qos,
            "region": region,
        }
        self._add_user(self.bus.write.aw, address, user)

        async with self._write_lock:
            aw_task = cocotb.start_soon(self._aw_source.send(address))
            w_task = cocotb.start_soon(
                self._send_write_data(data, strb, wuser)
            )
            await aw_task
            await w_task

            response = await self._b_sink.receive()
            return AxiWriteResponse(
                id=response["id"],
                resp=response["resp"],
                user=response.get("user"),
            )

    async def _send_write_data(self, data, strb, wuser):
        for index, (beat_data, beat_strb) in enumerate(zip(data, strb)):
            payload = {
                "data": beat_data,
                "strb": beat_strb,
                "last": int(index == len(data) - 1),
            }
            if wuser is not None:
                payload["user"] = wuser[index]
            await self._w_source.send(payload)

    def _validate_strobes(self, strobes, transfers):
        bus_mask = (1 << self.bus_bytes) - 1
        for index, (strobe, transfer) in enumerate(zip(strobes, transfers)):
            if type(strobe) is not int or strobe < 0:
                raise ValueError(f"strb[{index}] must be a non-negative integer")
            if strobe & ~bus_mask:
                raise ValueError(f"strb[{index}] exceeds the AXI data bus width")
            if strobe & ~transfer.strobe_mask:
                raise ValueError(
                    f"strb[{index}] enables lanes outside the transfer"
                )

    @staticmethod
    def _add_user(channel, payload, user):
        if channel.payload["user"] is not None:
            payload["user"] = user

    @staticmethod
    def _validate_length(length):
        if type(length) is not int:
            raise TypeError("len must be an integer AxLEN value")
        if not 0 <= length <= 255:
            raise ValueError("len must be in the AXI4 AxLEN range 0..255")

    @staticmethod
    def _validate_beats(name, values, expected_count):
        try:
            actual_count = builtins.len(values)
        except TypeError as error:
            raise TypeError(f"{name} must be a sequence") from error
        if actual_count != expected_count:
            raise ValueError(
                f"{name} must contain {expected_count} entries; "
                f"got {actual_count}"
            )
