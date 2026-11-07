"""Run the camera, tracker, board and desktop window together."""

from pathlib import Path
import sys
from time import monotonic

import cv2
import numpy as np

from .board import Board
from .camera import CAMERA_HELP, open_camera, read_frame
from .tracker import HandTracker
from .view import render


WINDOW = "AirBoard AI"
MAX_MISSED_FRAMES = 20


def check_model(model: Path) -> None:
    with HandTracker(model) as tracker:
        tracker.update(np.zeros((240, 320, 3), dtype=np.uint8))
    print("MediaPipe loaded the model and processed a test frame.")


def run(camera_index: int, backend: str, model: Path, output: Path) -> None:
    board = Board()
    try:
        with HandTracker(model) as tracker, open_camera(camera_index, backend) as (camera, frame):
            cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
            cv2.resizeWindow(WINDOW, 940, 480)
            missed = 0
            notice, notice_until = "", 0.0
            while True:
                if frame is None:
                    missed += 1
                    if missed >= MAX_MISSED_FRAMES:
                        raise RuntimeError(
                            "The camera stopped sending frames. Reconnect it and restart AirBoard. " + CAMERA_HELP
                        )
                else:
                    missed = 0
                    frame = cv2.flip(frame, 1)
                    if frame.shape[1] > 640:
                        width = frame.shape[1]
                        height = max(1, round(frame.shape[0] * 640 / width))
                        frame = cv2.resize(frame, (640, height), interpolation=cv2.INTER_AREA)

                hand = tracker.update(frame)
                board.update(hand)
                message = notice if monotonic() < notice_until else ""
                if missed:
                    message = "Camera interrupted"
                cv2.imshow(WINDOW, render(board, frame, hand, message))
                code = cv2.waitKey(30 if missed else 1) & 0xFF
                if code == 27 or chr(code).lower() == "q" or not window_is_open():
                    return

                key = chr(code).lower()
                if key == "s":
                    try:
                        path = board.save(output)
                        print(f"Saved {path.resolve()}", flush=True)
                        notice = "PNG saved. See terminal."
                    except (OSError, cv2.error) as error:
                        print(f"Could not save PNG: {error}", file=sys.stderr)
                        notice = "Save failed. See terminal."
                    notice_until = monotonic() + 3
                else:
                    board.apply_command(key)
                frame = read_frame(camera)
    except cv2.error as error:
        raise RuntimeError(f"OpenCV failed. Check the desktop OpenCV install. {error}") from error
    finally:
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            pass


def window_is_open() -> bool:
    try:
        return cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) >= 1
    except cv2.error:
        return False
