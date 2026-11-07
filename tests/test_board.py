from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import cv2
import numpy as np

from airboard.board import Board, COLORS, WHITE
from airboard.gestures import HandInput
from airboard.view import PANEL_WIDTH, render


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.board = Board()
        self.mark = HandInput((0.2, 0.4), True)
        self.x, self.y = self.mark.point(self.board.width, self.board.height)

    def test_hover_and_move_mode_do_not_draw(self):
        self.board.update(HandInput(self.mark.pointer, False))
        self.board.apply_command(" ")
        self.board.update(None)
        self.board.update(self.mark)
        self.assertTrue(np.all(self.board.image == 255))
        self.assertEqual(self.board.mode, "Move")
        self.board.apply_command(" ")
        self.assertEqual(self.board.mode, "Pen")

    def test_draws_connected_points(self):
        self.board.update(self.mark)
        self.board.update(HandInput((0.26, 0.4), True))
        self.assertEqual(tuple(self.board.image[self.y, self.x + 10]), COLORS["1"][1])

    def test_lift_or_tracking_loss_prevents_connecting_lines(self):
        for interruption in (HandInput((0.22, 0.4), False), None):
            with self.subTest(interruption=interruption):
                self.board.update(self.mark)
                self.board.update(interruption)
                self.board.update(HandInput((0.3, 0.4), True))
                self.assertEqual(tuple(self.board.image[self.y, self.x + 25]), WHITE)

    def test_large_jump_leaves_no_stray_line(self):
        self.board.update(self.mark)
        self.board.update(HandInput((0.8, 0.4), True))
        self.assertEqual(tuple(self.board.image[self.y, 320]), WHITE)

    def test_colors_select_pen_and_eraser_removes_ink(self):
        self.board.apply_command("e")
        self.board.apply_command("3")
        self.board.update(None)
        self.board.update(self.mark)
        self.assertEqual(self.board.mode, "Pen")
        self.assertEqual(tuple(self.board.image[self.y, self.x]), COLORS["3"][1])
        self.board.apply_command("e")
        self.board.update(None)
        self.board.update(self.mark)
        self.assertTrue(np.all(self.board.image == 255))

    def test_clear_waits_for_a_new_pinch(self):
        self.board.update(self.mark)
        self.board.apply_command("c")
        self.board.update(self.mark)
        self.assertTrue(np.all(self.board.image == 255))
        self.board.update(HandInput(self.mark.pointer, False))
        self.board.update(self.mark)
        self.assertFalse(np.all(self.board.image == 255))

    def test_render_and_export_keep_camera_and_cursor_out_of_png(self):
        self.board.update(self.mark)
        display = render(self.board, np.full((360, 640, 3), 128, dtype=np.uint8), self.mark, "")
        self.assertEqual(display.shape, (480, 640 + PANEL_WIDTH, 3))
        self.assertFalse(np.array_equal(display[:, :640], self.board.image))
        with TemporaryDirectory() as directory:
            output = Path(directory) / "Dessin blanc é"
            path = self.board.save(output)
            other_path = self.board.save(output)
            self.assertNotEqual(path, other_path)
            self.assertCountEqual(output.iterdir(), [path, other_path])
            png = cv2.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
            np.testing.assert_array_equal(png, self.board.image)

    def test_save_reports_unwritable_destination(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / "file.txt"
            file.touch()
            with self.assertRaises(OSError):
                self.board.save(file / "exports")
