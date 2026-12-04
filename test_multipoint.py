import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from multipoint import LevelRecorder, read_csv, phone_series, fit_calibration, timestamp

def synthetic():
    # Irregular staircase, non-repeating transitions, five levels.
    levels = [-46, -26, -38, -20, -32, -44, -23, -35]
    pc = [(t, float(levels[t//15])) for t in range(120)]
    phone = [(t, 39.) for t in range(7)]
    phone += [(t+7, 95+0.9*x+0.2*np.sin(t)) for t,x in pc]
    return pc, phone

class MultipointTests(unittest.TestCase):
    def test_alignment_and_fit(self):
        pc, phone = synthetic()
        result = fit_calibration(pc, phone)
        self.assertEqual(result["lag"], 7)
        self.assertTrue(result["acceptable"])
        self.assertLess(result["mae"], 0.4)
        self.assertGreaterEqual(result["bands"], 4)
        self.assertGreater(result["stable_count"], 80)

    def test_manual_lag(self):
        pc, phone = synthetic()
        result = fit_calibration(pc, phone, offset=7)
        self.assertTrue(result["acceptable"])

    def test_sparse_phone_samples(self):
        pc,phone=synthetic()
        result=fit_calibration(pc,phone[::5],offset=7)
        self.assertTrue(result["acceptable"])
        self.assertGreaterEqual(result["stable_count"],12)
        self.assertEqual(result["cadence"],5)
        self.assertLess(result["mae"],0.4)

    def test_constant_signal_rejected(self):
        with self.assertRaises(ValueError):
            fit_calibration([(i,-35.) for i in range(100)], [(i,60.) for i in range(100)])

    def test_inconsistent_feed_rejected(self):
        pc, phone = synthetic()
        rng = np.random.default_rng(42)
        phone = [(t, float(y + rng.normal(0, 15))) for t,y in phone]
        try:
            result = fit_calibration(pc, phone)
        except ValueError:
            return
        self.assertFalse(result["acceptable"])

    def test_csv_decimal_comma_and_elapsed(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"levels.csv"
            p.write_text("Time;LAeq\n" + "".join(f"{i};60,2\n" for i in range(40)), encoding="utf-8")
            headers, rows = read_csv(p)
            self.assertEqual(headers, ["Time","LAeq"])
            series = phone_series(rows,0,1,"seconds")
            self.assertEqual(series[5],(5.,60.2))

    def test_timestamp_formats(self):
        self.assertEqual(timestamp("1000","milliseconds"),1)
        self.assertEqual(timestamp("00:02:30.5","clock"),150.5)
        self.assertEqual(timestamp("1970-01-01T00:00:01Z","datetime"),1)

    def test_recorder_filters_clipping(self):
        r = LevelRecorder()
        with patch("multipoint.time.monotonic", side_effect=[100,100.1,100.6,101.2,101.7,102.2,102.7,103.0]), patch("multipoint.time.time",return_value=1000):
            r.start()
            for peak in (.1,.1,1.,1.,.1,.1):
                r.feed(-30,peak,.5)
            rows = r.stop()
        self.assertEqual([x[0] for x in rows],[1000.5,1002.5])
        self.assertAlmostEqual(rows[0][1],-30)
        self.assertEqual(r.elapsed(),3)
        self.assertFalse(r.active)

    def test_recording_automatically_stops_at_ten_minutes(self):
        r = LevelRecorder()
        with patch("multipoint.time.monotonic", side_effect=[100,699.1,700.0]), patch("multipoint.time.time", return_value=1000):
            r.start()
            r.feed(-30,.1,.5)
            r.feed(-30,.1,.5)
        self.assertFalse(r.active)
        self.assertEqual(r.elapsed(),600)
        self.assertEqual(len(r.stop()),1)

if __name__ == "__main__":
    unittest.main()
