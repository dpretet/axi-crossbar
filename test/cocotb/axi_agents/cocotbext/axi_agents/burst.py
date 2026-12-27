"""AXI burst address and byte-lane calculations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AxiTransfer:
    """Address and valid data lanes for one transfer in a burst."""

    address: int
    lower_lane: int
    upper_lane: int
    strobe_mask: int


def get_transfers(addr, length, size, burst, bus_bytes):
    """Return each beat's address and valid byte lanes.

    ``length`` is the raw AxLEN value, ``size`` is the raw AxSIZE value, and
    ``burst`` is the raw AxBURST value.
    """
    if type(addr) is not int or addr < 0:
        raise ValueError("addr must be a non-negative integer")
    if type(length) is not int or not 0 <= length <= 255:
        raise ValueError("len must be an AXI4 AxLEN value in the range 0..255")
    if type(size) is not int or not 0 <= size <= 7:
        raise ValueError("size must be a 3-bit AxSIZE value")
    if type(burst) is not int or burst not in (0, 1, 2):
        raise ValueError("burst must encode FIXED, INCR, or WRAP")
    if type(bus_bytes) is not int or bus_bytes <= 0:
        raise ValueError("bus_bytes must be a positive integer")
    if bus_bytes & (bus_bytes - 1):
        raise ValueError("AXI data bus width must be a power of two bytes")

    transfer_bytes = 1 << size
    if transfer_bytes > bus_bytes:
        raise ValueError("AxSIZE exceeds the AXI data bus width")

    beat_count = length + 1
    if burst != 1 and beat_count > 16:
        raise ValueError("FIXED and WRAP bursts cannot exceed 16 transfers")

    aligned_addr = (addr // transfer_bytes) * transfer_bytes
    wrap_size = transfer_bytes * beat_count
    wrap_base = (addr // wrap_size) * wrap_size
    if burst == 2:
        if beat_count not in (2, 4, 8, 16):
            raise ValueError("WRAP burst length must be 2, 4, 8, or 16")
        if addr != aligned_addr:
            raise ValueError("WRAP burst address must be aligned to AxSIZE")

    transfers = []
    for index in range(beat_count):
        if burst == 0:
            beat_addr = addr
        elif burst == 1:
            beat_addr = addr if index == 0 else aligned_addr + index * transfer_bytes
        else:
            beat_addr = addr + index * transfer_bytes
            if beat_addr >= wrap_base + wrap_size:
                beat_addr -= wrap_size

        bus_base = (beat_addr // bus_bytes) * bus_bytes
        lower_lane = beat_addr - bus_base
        beat_aligned_addr = (beat_addr // transfer_bytes) * transfer_bytes
        if beat_addr == beat_aligned_addr:
            upper_lane = lower_lane + transfer_bytes - 1
        else:
            upper_lane = beat_aligned_addr + transfer_bytes - 1 - bus_base

        if upper_lane >= bus_bytes:
            raise ValueError("Transfer byte lanes exceed the AXI data bus width")

        strobe_mask = ((1 << (upper_lane - lower_lane + 1)) - 1) << lower_lane
        transfers.append(AxiTransfer(
            address=beat_addr,
            lower_lane=lower_lane,
            upper_lane=upper_lane,
            strobe_mask=strobe_mask,
        ))

    first_byte = min(
        transfer.address - transfer.address % bus_bytes + transfer.lower_lane
        for transfer in transfers
    )
    last_byte = max(
        transfer.address - transfer.address % bus_bytes + transfer.upper_lane
        for transfer in transfers
    )
    if first_byte // 4096 != last_byte // 4096:
        raise ValueError("AXI bursts must not cross a 4KB address boundary")

    return tuple(transfers)
