#!/usr/bin/env python3
# coding: utf-8

# distributed under the mit license
# https://opensource.org/licenses/mit-license.php

"""A simple dummy test to check the python flow is ready"""

import cocotb
from cocotb.triggers import with_timeout

from tb import create_tb


@cocotb.test()
async def test_dummy(dut):
    """Read from an address in target 1's range and check its unique data."""
    await create_tb(dut)
