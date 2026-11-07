"""MediaPipe Tasks integration for a single hand in a video stream."""

from pathlib import Path
from time import monotonic_ns

import cv2
import numpy as np

from .gestures import HandInput, PinchGesture


class HandTracker:
    def __init__(self, model: Path) -> None:
        try:
            model_bytes = model.read_bytes()
        except OSError as error:
            raise RuntimeError(f"Could not read {model}. Follow the model download step in README.md.") from error

        import mediapipe as mp

        self._mp = mp
        self._gesture = PinchGesture()
        self._timestamp = -1
        vision = mp.tasks.vision
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=model_bytes),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
        )
        try:
            self._detector = vision.HandLandmarker.create_from_options(options)
        except (RuntimeError, ValueError) as error:
            raise RuntimeError(f"Could not initialize {model}. Download the model again. {error}") from error

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self._detector.close()

    def update(self, frame: np.ndarray | None) -> HandInput | None:
        if frame is None:
            return self._gesture.update(None, 0, 0)

        height, width = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        # MediaPipe VIDEO mode requires strictly increasing timestamps.
        self._timestamp = max(self._timestamp + 1, monotonic_ns() // 1_000_000)
        result = self._detector.detect_for_video(image, self._timestamp)
        hand = result.hand_landmarks[0] if result.hand_landmarks else None
        return self._gesture.update(hand, width, height)
