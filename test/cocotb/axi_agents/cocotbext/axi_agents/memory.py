"""Sparse, byte-addressable memory for an AXI target responder."""


class AxiMemory:
    """Store bytes by absolute address; unread locations return zero."""

    def __init__(self):
        self._bytes = {}

    def read_byte(self, address):
        """Return one byte, defaulting to zero when it has not been written."""
        self._validate_address(address)
        return self._bytes.get(address, 0)

    def write_byte(self, address, value):
        """Write one byte at an absolute address."""
        self._validate_address(address)
        if type(value) is not int or not 0 <= value <= 0xFF:
            raise ValueError("memory byte values must be integers in the range 0..255")
        self._bytes[address] = value

    def read(self, address, length):
        """Read a byte string from consecutive absolute addresses."""
        self._validate_address(address)
        if type(length) is not int or length < 0:
            raise ValueError("length must be a non-negative integer")
        return bytes(self.read_byte(address + offset) for offset in range(length))

    def write(self, address, data):
        """Write a byte string to consecutive absolute addresses."""
        self._validate_address(address)
        try:
            data = bytes(data)
        except (TypeError, ValueError) as error:
            raise TypeError("data must be a byte-oriented sequence") from error
        for offset, value in enumerate(data):
            self.write_byte(address + offset, value)

    @staticmethod
    def _validate_address(address):
        if type(address) is not int or address < 0:
            raise ValueError("address must be a non-negative integer")
