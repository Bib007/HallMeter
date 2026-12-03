import tempfile
import unittest
from pathlib import Path
from localization import read_language, translate, web_page

class LocalizationTests(unittest.TestCase):
    def test_language_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "settings.json"
            self.assertEqual(read_language(p), "da")
            p.write_text('{"language":"en"}', encoding="utf-8")
            self.assertEqual(read_language(p), "en")
            p.write_text('{"language":"xx"}', encoding="utf-8")
            self.assertEqual(read_language(p), "da")

    def test_status_and_unknown_text(self):
        self.assertEqual(translate("FOR LAVT", "en"), "TOO LOW")
        self.assertEqual(translate("PASSENDE", "en"), "GOOD")
        self.assertEqual(translate("FOR HØJT", "da"), "FOR HØJT")
        self.assertEqual(translate("Custom marker", "en"), "Custom marker")

    def test_web_template(self):
        from Main import WEB_HTML
        english = web_page(WEB_HTML, "en")
        danish = web_page(WEB_HTML, "da")
        self.assertIn('<html lang="en">', english)
        self.assertIn('<html lang="da">', danish)
        self.assertIn("Save two-point calibration", english)
        self.assertIn("Gem 2-punktskalibrering", danish)
        self.assertIn("Capture last 5 seconds", english)
        self.assertIn("docs/calibration.en.md", english)
        self.assertIn("docs/calibration.da.md", danish)
        self.assertIn('href="/?lang=en"', danish)
        self.assertIn("translated(s.status)", english)
        self.assertIn("translated(j.error)", english)

if __name__ == "__main__":
    unittest.main()
