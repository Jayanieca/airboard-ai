"""Render the whiteboard and live camera preview in a single window."""

import cv2
import numpy as np

from .board import Board, COLORS
from .gestures import HandInput, Point


PANEL_WIDTH = 300
PANEL = (39, 32, 25)
INK = (245, 241, 233)
MUTED = (198, 186, 171)
ACCENT = (238, 211, 92)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def text(image: np.ndarray, label: str, position: Point, size: float = 0.48, color=INK) -> None:
    cv2.putText(image, label, position, FONT, size, color, 1, cv2.LINE_AA)


def render(board: Board, frame: np.ndarray | None, hand: HandInput | None, notice: str) -> np.ndarray:
    display = np.empty((board.height, board.width + PANEL_WIDTH, 3), dtype=np.uint8)
    display[:, :board.width] = board.image
    canvas = display[:, :board.width]
    panel = display[:, board.width:]
    panel[:] = PANEL

    text(panel, "AIRBOARD AI", (16, 28), 0.73)
    text(panel, "LIVE CAMERA", (16, 51), 0.4, MUTED)
    panel[61:236, 16:284] = (30, 25, 20)
    if frame is not None:
        frame_height, frame_width = frame.shape[:2]
        scale = min(268 / frame_width, 175 / frame_height)
        width, height = max(1, round(frame_width * scale)), max(1, round(frame_height * scale))
        left, top = (PANEL_WIDTH - width) // 2, 61 + (175 - height) // 2
        panel[top:top + height, left:left + width] = cv2.resize(frame, (width, height))
        if hand is not None:
            x, y = hand.point(width, height)
            cv2.circle(panel, (left + x, top + y), 5, ACCENT, 2, cv2.LINE_AA)
    else:
        text(panel, "Waiting for camera frames...", (34, 152), 0.48, MUTED)

    if hand is not None:
        radius = 14 if board.mode == "Eraser" else 6
        cursor_color = (150, 100, 40) if hand.pinched and not board.move_only else (120, 120, 120)
        cv2.circle(canvas, hand.point(board.width, board.height), radius, cursor_color, 1, cv2.LINE_AA)

    color_name, _ = COLORS[board.color_key]
    text(panel, f"{board.mode.upper()}   /   {color_name}", (16, 263), 0.62, ACCENT)
    gesture = "Pinch to mark. Release to move."
    if hand is None:
        gesture = "Show one hand to the camera."
    elif board.move_only:
        gesture = "Move mode is locked on."
    text(panel, gesture, (16, 286), 0.47, MUTED)

    for offset, (key, (_, color)) in enumerate(COLORS.items()):
        x = 16 + offset * 54
        edge = ACCENT if key == board.color_key else MUTED
        cv2.rectangle(panel, (x, 303), (x + 46, 334), edge, 1)
        cv2.rectangle(panel, (x + 4, 307), (x + 42, 330), color, -1)
        text(panel, key, (x + 19, 324), 0.46)

    text(panel, "Space  Move / resume tool", (16, 362))
    text(panel, "D  Pen    E  Eraser    C  Clear", (16, 386))
    text(panel, "S  Save PNG     Q / Esc  Quit", (16, 410))
    text(panel, notice or "1-5 select a pen color", (16, 453), 0.48, ACCENT if notice else MUTED)
    return display
