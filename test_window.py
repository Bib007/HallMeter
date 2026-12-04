"""Headless layout checks; no audio device or web listener required."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtWidgets import QApplication
    from Main import MainWindow, stable_version
except ImportError as exc:
    IMPORT_ERROR = exc
else:
    IMPORT_ERROR = None

@unittest.skipIf(IMPORT_ERROR is not None, f"GUI dependencies unavailable: {IMPORT_ERROR}")
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_narrow_meter_keeps_markers_and_menu(self):
        with patch.object(MainWindow,"load_settings"), patch.object(MainWindow,"start_audio_stream"), patch.object(MainWindow,"save_settings"), patch("Main.create_server"):
            window=MainWindow()
            try:
                window.show();window.resize(100,640);self.app.processEvents()
                self.assertLessEqual(window.width(),110)
                self.assertTrue(window.brand_label.isHidden())
                self.assertFalse(window.menu_button.isHidden())
                self.assertTrue(window.meter.markers or window.markers)
                window.meter.markers=window.markers
                image=window.meter.grab();self.assertFalse(image.isNull())
                window.resize(250,640);self.app.processEvents()
                self.assertFalse(window.brand_label.isHidden())
                self.assertFalse(window.input_label.isHidden())
            finally:
                window.history_timer.stop();window.tray.hide();window.hide();window.deleteLater()

    def test_multipoint_dialog_constructs_in_both_languages(self):
        from Main import app_icon
        from multipoint_dialog import MultipointDialog
        with patch.object(MainWindow,"load_settings"), patch.object(MainWindow,"start_audio_stream"), patch.object(MainWindow,"save_settings"), patch("Main.create_server"):
            window=MainWindow()
            try:
                for lang in ("da","en"):
                    dialog=MultipointDialog(window, app_icon(), lang)
                    self.assertFalse(dialog.apply_button.isEnabled())
                    self.assertTrue(dialog.auto.isChecked())
                    dialog.plot.set_points([(0,50,51),(1,60,59),(2,55,55)])
                    self.assertFalse(dialog.plot.grab().isNull())
                    dialog.reject()
            finally:
                window.history_timer.stop();window.tray.hide();window.hide();window.deleteLater()

    def test_update_version_parser(self):
        self.assertGreater(stable_version("v1.0.10"),stable_version("1.0.2"))
        self.assertIsNone(stable_version("v1.0.0-beta.1"))
