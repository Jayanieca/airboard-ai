from types import SimpleNamespace
import unittest

from airboard.gestures import HandInput, PinchGesture


def landmarks(gap: float, scale: float = 1.0):
    hand = [SimpleNamespace(x=0.5, y=0.5) for _ in range(21)]
    hand[9].y -= 0.25 * scale
    hand[4].y -= 0.25 * scale * gap
    return hand


class GestureTests(unittest.TestCase):
    def test_pinch_hysteresis(self):
        gesture = PinchGesture()
        self.assertFalse(gesture.update(landmarks(0.34), 640, 480).pinched)
        self.assertTrue(gesture.update(landmarks(0.20), 640, 480).pinched)
        self.assertTrue(gesture.update(landmarks(0.34), 640, 480).pinched)
        self.assertFalse(gesture.update(landmarks(0.45), 640, 480).pinched)

    def test_size_change_preserves_pinch(self):
        for scale in (0.3, 0.7, 1.0):
            with self.subTest(scale=scale):
                self.assertTrue(PinchGesture().update(landmarks(0.20, scale), 640, 480).pinched)

    def test_loss_resets_pinch(self):
        gesture = PinchGesture()
        gesture.update(landmarks(0.20), 640, 480)
        self.assertIsNone(gesture.update(None, 640, 480))
        self.assertFalse(gesture.update(landmarks(0.34), 640, 480).pinched)

    def test_degenerate_landmarks_reset_pinch(self):
        gesture = PinchGesture()
        gesture.update(landmarks(0.20), 640, 480)
        self.assertIsNone(gesture.update(landmarks(0.20, 0), 640, 480))
        self.assertFalse(gesture.pinched)

    def test_offscreen_pointer_is_clamped(self):
        self.assertEqual(HandInput((-0.2, 1.2), False).point(640, 480), (0, 479))
