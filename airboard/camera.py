"""Open and validate a webcam using OpenCV's capture backends."""

from collections.abc import Iterator
from contextlib import contextmanager
import sys
import time

import cv2
import numpy as np


BACKENDS = {"dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF, "any": cv2.CAP_ANY}
CAMERA_HELP = (
    "Check the privacy shutter, close other apps using the camera, and allow desktop camera "
    "access in Windows Settings. Try --camera 1 or --backend any."
)


def read_frame(capture: cv2.VideoCapture) -> np.ndarray | None:
    try:
        ok, frame = capture.read()
    except cv2.error:
        return None
    return frame if ok and frame is not None and frame.size else None


@contextmanager
def open_camera(index: int, backend: str) -> Iterator[tuple[cv2.VideoCapture, np.ndarray]]:
    if backend == "auto":
        candidates = ("dshow", "msmf") if sys.platform == "win32" else ("any",)
    else:
        candidates = (backend,)

    for name in candidates:
        capture = cv2.VideoCapture()
        try:
            try:
                opened = capture.open(index, BACKENDS[name])
                if opened:
                    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            except cv2.error:
                opened = False
            if not opened:
                continue

            # Some devices report success before their first frame arrives.
            for attempt in range(6):
                if attempt:
                    time.sleep(0.06)
                frame = read_frame(capture)
                if frame is not None:
                    print(f"Camera {index} opened using {name}.", flush=True)
                    yield capture, frame
                    return
        finally:
            capture.release()

    raise RuntimeError(f"Camera {index} gave no frames ({', '.join(candidates)}). {CAMERA_HELP}")
