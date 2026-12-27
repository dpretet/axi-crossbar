"""Result records returned by AXI transaction helpers."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AxiReadBeat:
    """One accepted R-channel beat."""

    id: int
    data: int
    resp: int
    last: int
    user: Optional[int] = None


@dataclass(frozen=True)
class AxiWriteResponse:
    """One accepted B-channel response."""

    id: int
    resp: int
    user: Optional[int] = None
