#!/usr/bin/env python3
# coding: utf-8

# distributed under the mit license
# https://opensource.org/licenses/mit-license.php

"""Directed address-routing smoke test using cocotbext-axi."""

import cocotb
from cocotb.triggers import with_timeout
from cocotbext.axi import AxiBus, AxiMaster, AxiRam

from tb_axi4_4x4 import create_tb


@cocotb.test()
async def test_read_routes_to_address_selected_target(dut):
    """Read from an address in target 1's range and check its unique data."""
    await create_tb(dut)

    address = 0x1040
    read_data = [
        bytes((0xA0 + index, 0xB0 + index, 0xC0 + index, 0xD0 + index))
        for index in range(4)
    ]

    # The first initiator uses ID range 0x10-0x1f in tb_axi4_4x4.sv.
    initiator = AxiMaster(
        AxiBus.from_prefix(dut, "slv0"),
        dut.slv0_aclk,
        dut.slv0_aresetn,
        reset_active_level=False,
    )

    targets = []
    for index in range(4):
        prefix = f"mst{index}"
        target = AxiRam(
            AxiBus.from_prefix(dut, prefix),
            getattr(dut, f"{prefix}_aclk"),
            getattr(dut, f"{prefix}_aresetn"),
            reset_active_level=False,
            size=1 << 16,
        )
        target.write(address, read_data[index])
        targets.append(target)

    result = await with_timeout(
        initiator.read(address, len(read_data[1]), arid=0x10),
        100,
        "us",
    )

    assert result.data == read_data[1], (
        f"address 0x{address:04x} returned {result.data.hex()}, "
        f"expected data from target 1: {read_data[1].hex()}"
    )
    assert int(result.resp) == 0, f"unexpected AXI read response: {result.resp}"
