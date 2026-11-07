from contextlib import contextmanager
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import cv2
import numpy as np

from airboard.app import MAX_MISSED_FRAMES, run
from airboard.camera import BACKENDS, open_camera, read_frame


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.frame = np.zeros((480, 640, 3), dtype=np.uint8)

    def test_auto_falls_back_if_first_backend_gives_no_frames(self):
        first = Mock()
        first.open.return_value = True
        first.read.return_value = (False, None)
        second = Mock()
        second.open.return_value = True
        second.read.side_effect = [(False, None), (True, self.frame)]

        with patch("airboard.camera.sys.platform", "win32"), patch("airboard.camera.time.sleep"):
            with patch("airboard.camera.cv2.VideoCapture", side_effect=(first, second)):
                with open_camera(2, "auto") as (capture, frame):
                    self.assertIs(capture, second)
                    self.assertIs(frame, self.frame)
                    first.release.assert_called_once()
                    second.release.assert_not_called()

        first.open.assert_called_once_with(2, BACKENDS["dshow"])
        second.open.assert_called_once_with(2, BACKENDS["msmf"])
        second.release.assert_called_once()

    def test_unavailable_camera_gives_actionable_error_and_releases(self):
        camera = Mock()
        camera.open.return_value = False
        with patch("airboard.camera.cv2.VideoCapture", return_value=camera):
            with self.assertRaisesRegex(RuntimeError, r"Camera 7.*Windows Settings"):
                with open_camera(7, "any"):
                    self.fail("An unopened camera should never be returned.")
        camera.release.assert_called_once()

    def test_read_frame_handles_empty_frame_and_opencv_error(self):
        camera = Mock()
        camera.read.side_effect = [(True, np.empty(0)), cv2.error("disconnected")]
        self.assertIsNone(read_frame(camera))
        self.assertIsNone(read_frame(camera))

    def test_app_recovers_from_temporary_frame_loss(self):
        self.check_frame_loss([None, self.frame], [255, 255, ord("q")])

    def test_app_exits_after_repeated_frame_loss(self):
        with self.assertRaisesRegex(RuntimeError, "stopped sending frames"):
            self.check_frame_loss([None] * MAX_MISSED_FRAMES, [255] * MAX_MISSED_FRAMES)

    def check_frame_loss(self, subsequent_frames, keys):
        camera = Mock()
        tracker = Mock()
        tracker.update.return_value = None

        @contextmanager
        def camera_session(*args):
            try:
                yield camera, self.frame
            finally:
                camera.release()

        with (
            patch("airboard.app.open_camera", side_effect=camera_session),
            patch("airboard.app.HandTracker") as tracker_class,
            patch("airboard.app.read_frame", side_effect=subsequent_frames),
            patch("airboard.app.cv2.namedWindow"),
            patch("airboard.app.cv2.resizeWindow"),
            patch("airboard.app.cv2.imshow"),
            patch("airboard.app.cv2.waitKey", side_effect=keys),
            patch("airboard.app.cv2.getWindowProperty", return_value=1),
            patch("airboard.app.cv2.destroyAllWindows") as close_window,
        ):
            tracker_class.return_value.__enter__.return_value = tracker
            try:
                run(0, "auto", Path("model.task"), Path("exports"))
            finally:
                camera.release.assert_called_once()
                close_window.assert_called_once()
                tracker_class.return_value.__exit__.assert_called_once()

        self.assertIsNone(tracker.update.call_args_list[1].args[0])
        self.assertEqual(tracker.update.call_count, 3)
