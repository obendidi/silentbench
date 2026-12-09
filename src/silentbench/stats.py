"""Wilson score intervals for outcome rates."""

from __future__ import annotations

import math


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float] | None:
    if total <= 0:
        return None
    if successes < 0 or successes > total:
        raise ValueError(f"successes {successes} outside 0..{total}")
    phat = successes / total
    z2 = z * z
    denom = 1 + z2 / total
    center = (phat + z2 / (2 * total)) / denom
    margin = z * math.sqrt((phat * (1 - phat) + z2 / (4 * total)) / total) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))
