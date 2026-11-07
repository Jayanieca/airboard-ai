"""Translate MediaPipe hand landmarks into a pointer and pinch state."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import hypot
from typing import Protocol


class Landmark(Protocol):
    x: float
    y: float


Point = tuple[int, int]
PINCH_ON = 0.27
PINCH_OFF = 0.40
WRIST, THUMB_TIP, INDEX_BASE, INDEX_TIP, MIDDLE_BASE, PINKY_BASE = 0, 4, 5, 8, 9, 17


@dataclass(frozen=True)
class HandInput:
    pointer: tuple[float, float]
    pinched: bool

    def point(self, width: int, height: int) -> Point:
        x, y = self.pointer
        return (
            max(0, min(width - 1, round(x * (width - 1)))),
            max(0, min(height - 1, round(y * (height - 1)))),
        )


class PinchGesture:
    def __init__(self) -> None:
        self.pinched = False

    def update(self, hand: Sequence[Landmark] | None, width: int, height: int) -> HandInput | None:
        if not hand:
            self.pinched = False
            return None

        def distance(first: int, second: int) -> float:
            a, b = hand[first], hand[second]
            return hypot((a.x - b.x) * width, (a.y - b.y) * height)

        # Scale the thumb/index gap to the palm so camera distance matters less.
        palm = max(distance(WRIST, MIDDLE_BASE), distance(INDEX_BASE, PINKY_BASE))
        if palm < 1:
            self.pinched = False
            return None

        gap = distance(THUMB_TIP, INDEX_TIP) / palm
        # Use two thresholds so noise near the closing point won't lift the pen.
        self.pinched = gap < (PINCH_OFF if self.pinched else PINCH_ON)
        tip = hand[INDEX_TIP]
        return HandInput((tip.x, tip.y), self.pinched)
