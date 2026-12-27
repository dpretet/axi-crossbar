"""Composition of AXI channel bindings into read, write, and full buses."""

from .channels import (
    AxiArChannel,
    AxiAwChannel,
    AxiBChannel,
    AxiRChannel,
    AxiWChannel,
    _find_signal,
)


class AxiWriteChannels:
    """The AW, W, and B channel bindings."""

    def __init__(self, dut, prefix=""):
        self.aw = AxiAwChannel(dut, prefix)
        self.w = AxiWChannel(dut, prefix)
        self.b = AxiBChannel(dut, prefix)


class AxiReadChannels:
    """The AR and R channel bindings."""

    def __init__(self, dut, prefix=""):
        self.ar = AxiArChannel(dut, prefix)
        self.r = AxiRChannel(dut, prefix)


class AxiBus:
    """All five role-neutral AXI channel bindings for one interface."""

    def __init__(self, write, read, clock=None):
        self.write = write
        self.read = read
        self.clock = clock

    @classmethod
    def bind(cls, dut, prefix=""):
        """Bind channels using exact names, optionally prefixed.

        With an empty prefix, signal names must match exactly, including case.
        With a prefix, the full expected name must match exactly except for
        letter case. Separators and all other characters remain significant.
        """
        write = AxiWriteChannels(dut, prefix)
        read = AxiReadChannels(dut, prefix)
        clock = _find_signal(dut, prefix, "aclk", required=False)
        return cls(write, read, clock)
