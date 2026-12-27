# distributed under the mit license
# https://opensource.org/licenses/mit-license.php

"""Smoke-test the project-owned AXI master and memory-backed responder."""

import cocotb
from cocotb.triggers import (
    Combine,
    Event,
    ReadOnly,
    RisingEdge,
    SimTimeoutError,
    with_timeout,
)
from cocotbext.axi_agents import AxiMaster, AxiResponder

from tb_axi4_4x4 import create_tb


async def monitor_source_stability(channel, clock, stalled_edges):
    """Check a source keeps VALID and its payload stable until READY."""
    held_payload = None
    fields = tuple(
        (name, signal)
        for name, signal in channel.payload.items()
        if signal is not None
    )

    while True:
        await RisingEdge(clock)
        # Sample at the edge before sequential interface signals update.

        if not int(channel.valid.value):
            assert held_payload is None, "source dropped VALID before handshake"
            continue

        payload = tuple((name, int(signal.value)) for name, signal in fields)
        if held_payload is not None:
            assert payload == held_payload, "source changed payload while stalled"

        if int(channel.ready.value):
            held_payload = None
        else:
            held_payload = payload
            stalled_edges[0] += 1


@cocotb.test()
async def test_read_times_out_without_a_responder(dut):
    """An unanswered transaction must raise the configured timeout."""
    await create_tb(dut)
    master = AxiMaster(dut, "slv0")

    timed_out = False
    try:
        await with_timeout(
            master.read(
                addr=0x201,
                len=0,
                size=2,
                burst=1,
                id=0x10,
            ),
            1,
            "us",
        )
    except SimTimeoutError:
        timed_out = True

    assert timed_out, "read completed without a responder instead of timing out"


@cocotb.test()
async def test_memory_backed_axi_round_trip(dut):
    """Write and read a narrow burst through the crossbar to target zero."""
    await create_tb(dut)

    master = AxiMaster(dut, "slv0")
    target = AxiResponder(dut, "mst0")

    # Add reproducible stalls on both sides to exercise ready/valid backpressure.
    master.configure_timing(
        seed=17,
        valid_gap_max={"aw": 1, "w": 1, "ar": 1},
        ready_stall_max={"b": 1, "r": 1},
    )
    target.configure_timing(
        seed=29,
        valid_gap_max={"b": 1, "r": 1},
        ready_stall_max={"aw": 1, "w": 1, "ar": 1},
    )
    target.start()

    try:
        try:
            await master.write(
                addr=0x201,
                len=0,
                size=1,
                burst=1,
                id=0x10,
                data=[0xAABBCCDD],
                strb=[0xF],
            )
        except ValueError as error:
            assert "outside the transfer" in str(error)
        else:
            raise AssertionError("invalid narrow-transfer strobe was accepted")

        # Two-byte transfers from an unaligned address exercise byte-lane strobes.
        write_response = await with_timeout(
            master.write(
                addr=0x201,
                len=1,
                size=1,
                burst=1,
                id=0x10,
                data=[0xAABBCCDD, 0x11223344],
                strb=[],
            ),
            100,
            "us",
        )
        read_beats = await with_timeout(
            master.read(
                addr=0x201,
                len=1,
                size=1,
                burst=1,
                id=0x11,
            ),
            100,
            "us",
        )

        full_write_response = await with_timeout(
            master.write(
                addr=0x204,
                len=0,
                size=2,
                burst=1,
                id=0x12,
                data=[0xCAFEBABE],
                strb=[],
            ),
            100,
            "us",
        )
        full_read = await with_timeout(
            master.read(
                addr=0x204,
                len=0,
                size=2,
                burst=1,
                id=0x13,
            ),
            100,
            "us",
        )

        partial_write_response = await with_timeout(
            master.write(
                addr=0x204,
                len=0,
                size=2,
                burst=1,
                id=0x14,
                data=[0xAABBCCDD],
                strb=[0x5],
            ),
            100,
            "us",
        )
        partial_read = await with_timeout(
            master.read(
                addr=0x204,
                len=0,
                size=2,
                burst=1,
                id=0x15,
            ),
            100,
            "us",
        )

        fixed_write_response = await with_timeout(
            master.write(
                addr=0x208,
                len=1,
                size=2,
                burst=0,
                id=0x16,
                data=[0x11111111, 0x22222222],
                strb=[],
            ),
            100,
            "us",
        )
        fixed_read = await with_timeout(
            master.read(
                addr=0x208,
                len=1,
                size=2,
                burst=0,
                id=0x17,
            ),
            100,
            "us",
        )

        wrap_data = [0x01020304, 0x11121314, 0x21222324, 0x31323334]
        wrap_write_response = await with_timeout(
            master.write(
                addr=0x31C,
                len=3,
                size=2,
                burst=2,
                id=0x18,
                data=wrap_data,
                strb=[],
            ),
            100,
            "us",
        )
        wrap_read = await with_timeout(
            master.read(
                addr=0x31C,
                len=3,
                size=2,
                burst=2,
                id=0x19,
            ),
            100,
            "us",
        )
    finally:
        target.stop()

    assert (write_response.id, write_response.resp) == (0x10, 0)
    assert [(beat.id, beat.resp, beat.last, beat.data) for beat in read_beats] == [
        (0x11, 0, 0, 0x0000CC00),
        (0x11, 0, 1, 0x11220000),
    ]
    assert target.memory.read(0x201, 3) == bytes((0xCC, 0x22, 0x11))
    assert (full_write_response.id, full_write_response.resp) == (0x12, 0)
    assert full_read[0].data == 0xCAFEBABE
    assert (partial_write_response.id, partial_write_response.resp) == (0x14, 0)
    assert partial_read[0].data == 0xCABBBADD
    assert (fixed_write_response.id, fixed_write_response.resp) == (0x16, 0)
    assert [beat.data for beat in fixed_read] == [0x22222222, 0x22222222]
    assert [beat.last for beat in fixed_read] == [0, 1]
    assert (wrap_write_response.id, wrap_write_response.resp) == (0x18, 0)
    assert [beat.data for beat in wrap_read] == wrap_data
    assert [beat.last for beat in wrap_read] == [0, 0, 0, 1]


@cocotb.test()
async def test_responder_response_codes_and_memory(dut):
    """Return configured SLVERR codes while preserving memory readback."""
    await create_tb(dut)

    master = AxiMaster(dut, "slv0")
    target = AxiResponder(dut, "mst0")
    target.configure_responses(bresp=2, rresp=2)
    target.start()

    try:
        write_response = await with_timeout(
            master.write(
                addr=0x240,
                len=0,
                size=2,
                burst=1,
                id=0x10,
                data=[0xDEADBEEF],
                strb=[],
            ),
            100,
            "us",
        )
        read_beats = await with_timeout(
            master.read(
                addr=0x240,
                len=0,
                size=2,
                burst=1,
                id=0x11,
            ),
            100,
            "us",
        )
    finally:
        target.stop()

    assert (write_response.id, write_response.resp) == (0x10, 2)
    assert [(beat.id, beat.resp, beat.last, beat.data) for beat in read_beats] == [
        (0x11, 2, 1, 0xDEADBEEF),
    ]
    assert target.memory.read(0x240, 4) == bytes.fromhex("efbeadde")


@cocotb.test()
async def test_multiple_initiators_route_and_share_target_memory(dut):
    """Check shared target storage, separate memories, and concurrent traffic."""
    await create_tb(dut)

    master0 = AxiMaster(dut, "slv0")
    master1 = AxiMaster(dut, "slv1")
    target0 = AxiResponder(dut, "mst0")
    target1 = AxiResponder(dut, "mst1")
    assert target0.memory is not target1.memory

    master0.configure_timing(
        seed=41,
        valid_gap_max={"aw": 1, "w": 1, "ar": 1},
        ready_stall_max={"b": 1, "r": 1},
    )
    master1.configure_timing(
        seed=43,
        valid_gap_max={"aw": 1, "w": 1, "ar": 1},
        ready_stall_max={"b": 1, "r": 1},
    )
    target0.configure_timing(
        seed=47,
        valid_gap_max={"b": 1, "r": 1},
        ready_stall_max={"aw": 4, "w": 4, "ar": 4},
    )
    target1.configure_timing(
        seed=53,
        valid_gap_max={"b": 1, "r": 1},
        ready_stall_max={"aw": 4, "w": 4, "ar": 4},
    )
    target0.start()
    target1.start()

    stalled_edges = [0]
    monitored_channels = (
        (master0.bus.write.aw, master0.clock),
        (master0.bus.write.w, master0.clock),
        (master0.bus.write.b, master0.clock),
        (master0.bus.read.ar, master0.clock),
        (master0.bus.read.r, master0.clock),
        (master1.bus.write.aw, master1.clock),
        (master1.bus.write.w, master1.clock),
        (master1.bus.write.b, master1.clock),
        (master1.bus.read.ar, master1.clock),
        (master1.bus.read.r, master1.clock),
        (target0.bus.write.aw, target0.clock),
        (target0.bus.write.w, target0.clock),
        (target0.bus.write.b, target0.clock),
        (target0.bus.read.ar, target0.clock),
        (target0.bus.read.r, target0.clock),
        (target1.bus.write.aw, target1.clock),
        (target1.bus.write.w, target1.clock),
        (target1.bus.write.b, target1.clock),
        (target1.bus.read.ar, target1.clock),
        (target1.bus.read.r, target1.clock),
    )
    monitors = [
        cocotb.start_soon(monitor_source_stability(channel, clock, stalled_edges))
        for channel, clock in monitored_channels
    ]

    async def write_after(start, master, addr, ident, value):
        await start.wait()
        return await with_timeout(
            master.write(
                addr=addr,
                len=0,
                size=2,
                burst=1,
                id=ident,
                data=[value],
                strb=[],
            ),
            100,
            "us",
        )

    async def read_after(start, master, addr, ident):
        await start.wait()
        return await with_timeout(
            master.read(
                addr=addr,
                len=0,
                size=2,
                burst=1,
                id=ident,
            ),
            100,
            "us",
        )

    try:
        # Both initiators write concurrently to target 0.
        write_start = Event()
        write0 = cocotb.start_soon(
            write_after(write_start, master0, 0x100, 0x10, 0xA0B0C0D0)
        )
        write1 = cocotb.start_soon(
            write_after(write_start, master1, 0x104, 0x20, 0x11223344)
        )
        await RisingEdge(dut.aclk)
        write_start.set()
        await Combine(write0, write1)
        response0 = await write0
        response1 = await write1

        # While master 0 writes target 1, master 1 reads master 0's target-0 data.
        second_start = Event()
        target1_write = cocotb.start_soon(
            write_after(second_start, master0, 0x1100, 0x10, 0x55667788)
        )
        shared_read = cocotb.start_soon(
            read_after(second_start, master1, 0x100, 0x20)
        )
        await RisingEdge(dut.aclk)
        second_start.set()
        await Combine(target1_write, shared_read)
        response_target1 = await target1_write
        shared_data = await shared_read

        read_start = Event()
        target0_read = cocotb.start_soon(
            read_after(read_start, master0, 0x104, 0x10)
        )
        target1_read = cocotb.start_soon(
            read_after(read_start, master1, 0x1100, 0x20)
        )
        await RisingEdge(dut.aclk)
        read_start.set()
        await Combine(target0_read, target1_read)
        data_from_target0 = await target0_read
        data_from_target1 = await target1_read
    finally:
        for monitor in monitors:
            monitor.cancel()
        target0.stop()
        target1.stop()

    assert (response0.id, response0.resp) == (0x10, 0)
    assert (response1.id, response1.resp) == (0x20, 0)
    assert (response_target1.id, response_target1.resp) == (0x10, 0)
    assert [(beat.id, beat.data) for beat in shared_data] == [
        (0x20, 0xA0B0C0D0),
    ]
    assert [(beat.id, beat.data) for beat in data_from_target0] == [
        (0x10, 0x11223344),
    ]
    assert [(beat.id, beat.data) for beat in data_from_target1] == [
        (0x20, 0x55667788),
    ]
    assert stalled_edges[0] > 0, "test traffic did not exercise backpressure"


@cocotb.test()
async def test_single_master_read_write_overlap(dut):
    """Keep independent read and write transactions active together."""
    await create_tb(dut)

    master = AxiMaster(dut, "slv0")
    target = AxiResponder(dut, "mst0")
    target.memory.write(0x180, bytes.fromhex("78563412"))
    target.start()

    start = Event()

    async def read_after_start():
        await start.wait()
        return await with_timeout(
            master.read(
                addr=0x180,
                len=0,
                size=2,
                burst=1,
                id=0x11,
            ),
            100,
            "us",
        )

    async def write_after_start():
        await start.wait()
        return await with_timeout(
            master.write(
                addr=0x184,
                len=0,
                size=2,
                burst=1,
                id=0x10,
                data=[0xABCDEF01],
                strb=[],
            ),
            100,
            "us",
        )

    read_task = cocotb.start_soon(read_after_start())
    write_task = cocotb.start_soon(write_after_start())

    async def wait_for_ar_aw_overlap():
        while True:
            await RisingEdge(master.clock)
            await ReadOnly()
            if (
                int(master.bus.read.ar.valid.value)
                and int(master.bus.write.aw.valid.value)
            ):
                return

    try:
        await RisingEdge(master.clock)
        start.set()
        await with_timeout(wait_for_ar_aw_overlap(), 10, "us")
        await with_timeout(Combine(read_task, write_task), 100, "us")
        read_beats = await read_task
        write_response = await write_task
    finally:
        if not read_task.done():
            read_task.cancel()
        if not write_task.done():
            write_task.cancel()
        target.stop()

    assert [(beat.id, beat.data, beat.resp, beat.last) for beat in read_beats] == [
        (0x11, 0x12345678, 0, 1),
    ]
    assert (write_response.id, write_response.resp) == (0x10, 0)
    assert target.memory.read(0x184, 4) == bytes.fromhex("01efcdab")
