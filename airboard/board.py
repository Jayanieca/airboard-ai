"""In-memory whiteboard, stroke handling and PNG export."""

from datetime import datetime
from math import dist
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

import cv2
import numpy as np

from .gestures import HandInput


WHITE = (255, 255, 255)
# OpenCV uses blue, green, red channel order.
COLORS = {
    "1": ("Black", (33, 30, 28)),
    "2": ("Blue", (210, 102, 37)),
    "3": ("Red", (64, 63, 199)),
    "4": ("Green", (99, 134, 25)),
    "5": ("Purple", (166, 77, 132)),
}


class Board:
    def __init__(self, width: int = 640, height: int = 480) -> None:
        self.width, self.height = width, height
        self.image = np.full((height, width, 3), 255, dtype=np.uint8)
        self.color_key = "1"
        self.tool = "Pen"
        self.move_only = False
        self._previous: tuple[float, float] | None = None
        self._wait_for_release = False

    @property
    def mode(self) -> str:
        return "Move" if self.move_only else self.tool

    def apply_command(self, key: str) -> None:
        if key == " ":
            self.move_only = not self.move_only
        elif key in ("d", "e"):
            self.tool = "Pen" if key == "d" else "Eraser"
            self.move_only = False
        elif key in COLORS:
            self.color_key = key
            self.tool = "Pen"
            self.move_only = False
        elif key == "c":
            self.image.fill(255)
        else:
            return
        self._previous = None
        self._wait_for_release = True

    def update(self, hand: HandInput | None) -> None:
        if hand is None or not hand.pinched:
            self._previous = None
            self._wait_for_release = False
            return
        if self.move_only or self._wait_for_release:
            return

        point = hand.point(self.width, self.height)
        color, size = (WHITE, 28) if self.tool == "Eraser" else (COLORS[self.color_key][1], 5)
        previous = self._previous
        # A large one-frame jump is a new mark. This avoids long stray lines.
        if previous is None or dist(point, previous) > 0.20 * min(self.width, self.height):
            cv2.circle(self.image, point, size // 2, color, -1, cv2.LINE_AA)
            self._previous = point
            return

        x, y = previous
        next_x = x + 0.55 * (point[0] - x)
        next_y = y + 0.55 * (point[1] - y)
        cv2.line(self.image, (round(x), round(y)), (round(next_x), round(next_y)), color, size, cv2.LINE_AA)
        self._previous = next_x, next_y

    def save(self, directory: Path) -> Path:
        ok, data = cv2.imencode(".png", self.image)
        if not ok:
            raise OSError("OpenCV could not encode the board as PNG.")
        directory.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        path = directory / f"airboard-{timestamp}-{uuid4().hex[:8]}.png"
        temporary = None
        try:
            with NamedTemporaryFile(dir=directory, suffix=".tmp", delete=False) as file:
                temporary = Path(file.name)
                file.write(data.tobytes())
            # Publish the finished file in one step, including on Windows.
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return path
