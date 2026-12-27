"""Role-neutral signal bindings for the five AXI channels."""


def _find_signal(dut, prefix, suffix, required=True):
    """Find an exact signal name, optionally ignoring letter case."""
    name = f"{prefix}_{suffix}" if prefix else suffix

    if not prefix:
        try:
            return getattr(dut, name)
        except AttributeError:
            if required:
                raise AttributeError(f"Required AXI signal is missing: {name}") from None
            return None

    matches = [handle_name for handle_name in dir(dut)
               if handle_name.casefold() == name.casefold()]
    if len(matches) == 1:
        return getattr(dut, matches[0])
    if not matches and not required:
        return None
    if not matches:
        raise AttributeError(f"Required AXI signal is missing: {name}")
    raise AttributeError(f"AXI signal name is ambiguous ignoring case: {name}")


class AxiChannel:
    """Bind the valid/ready signals and payload fields for one AXI channel."""

    channel_name = ""
    required_fields = ()
    optional_fields = ("user",)

    def __init__(self, dut, prefix=""):
        self.prefix = prefix
        self.valid = _find_signal(dut, prefix, f"{self.channel_name}valid")
        self.ready = _find_signal(dut, prefix, f"{self.channel_name}ready")

        self.payload = {
            field: _find_signal(dut, prefix, f"{self.channel_name}{field}")
            for field in self.required_fields
        }
        self.payload.update({
            field: _find_signal(
                dut, prefix, f"{self.channel_name}{field}", required=False
            )
            for field in self.optional_fields
        })


class AxiAwChannel(AxiChannel):
    """AXI write-address channel."""

    channel_name = "aw"
    required_fields = (
        "id", "addr", "len", "size", "burst", "lock", "cache", "prot", "qos",
        "region",
    )


class AxiWChannel(AxiChannel):
    """AXI write-data channel."""

    channel_name = "w"
    required_fields = ("data", "strb", "last")


class AxiBChannel(AxiChannel):
    """AXI write-response channel."""

    channel_name = "b"
    required_fields = ("id", "resp")


class AxiArChannel(AxiChannel):
    """AXI read-address channel."""

    channel_name = "ar"
    required_fields = (
        "id", "addr", "len", "size", "burst", "lock", "cache", "prot", "qos",
        "region",
    )


class AxiRChannel(AxiChannel):
    """AXI read-data channel."""

    channel_name = "r"
    required_fields = ("id", "data", "resp", "last")
