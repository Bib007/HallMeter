import math
import unittest
import numpy as np
from audio_levels import LevelHistory, LevelProcessor, status_for, validate_calibration, calibrated_level, dbfs_from_rms


class AudioLevelsTests(unittest.TestCase):
    def test_original_gain_mapping_is_preserved(self):
        p = LevelProcessor(gain=547, attack_s=0.001, release_s=0.001)
        # RMS .1 in the audio signal => nominal level 54.7
        level=p.process(np.full(4410,0.1),44100)
        self.assertAlmostEqual(level,54.7,places=2)

    def test_right_only_stereo_signal_is_not_ignored(self):
        p=LevelProcessor(gain=547,attack_s=.001)
        a=np.zeros((4410,2));a[:,1]=0.2
        level=p.process(a,44100)
        self.assertGreater(level,70)

    def test_time_based_smoothing_independent_of_block_size(self):
        x=np.full(44100,.1)
        p=LevelProcessor(gain=547)
        single=p.process(x,44100)
        q=LevelProcessor(gain=547)
        multiple=0
        for chunk in np.split(x,20):
            multiple=q.process(chunk,44100)
        self.assertAlmostEqual(single,multiple,places=6)

    def test_clipping_indicator_within_range(self):
        p=LevelProcessor(gain=547,attack_s=.001)
        self.assertLessEqual(p.process(np.ones(4410),44100),100)
        self.assertGreaterEqual(p.process(np.zeros(4410),44100),0)

    def test_status_thresholds(self):
        self.assertEqual(status_for(45.9,46,82),('FOR LAVT','low'))
        self.assertEqual(status_for(46,46,82),('PASSENDE','good'))
        self.assertEqual(status_for(82,46,82),('FOR HØJT','high'))

    def test_silence_decays(self):
        p=LevelProcessor(gain=547)
        p.process(np.ones(44100)*.1,44100)
        before=p.level
        p.process(np.zeros(44100),44100)
        self.assertLess(p.level,before)
        self.assertGreaterEqual(p.level,0)

    def test_pause_is_not_mistaken_for_low_speech(self):
        p=LevelProcessor(gain=547)
        p.process(np.full(4410, .1),44100)
        self.assertFalse(p.quiet)
        p.process(np.zeros(44100),44100)
        self.assertTrue(p.quiet)
        p.process(np.full(4410, .1),44100)
        self.assertFalse(p.quiet)

    def test_history_is_bounded_and_chronological(self):
        h = LevelHistory(max_points=3)
        for i in range(5):
            h.add(i*20, timestamp_ms=1000+i*1000)
        self.assertEqual(h.snapshot(), [[3000,40.0,False],[4000,60.0,False],[5000,80.0,False]])

    def test_history_distinguishes_pause_from_disconnected(self):
        h = LevelHistory()
        h.add(0, quiet=True, timestamp_ms=1000)
        h.add(None, quiet=True, timestamp_ms=2000)
        self.assertEqual(h.snapshot(), [[1000,0.0,True],[2000,None,False]])

    def test_history_snapshot_is_detached(self):
        h = LevelHistory()
        h.add(50, timestamp_ms=1000)
        h.snapshot()[0][1] = 99
        self.assertEqual(h.snapshot()[0][1],50.0)

    def test_logarithmic_two_point_calibration(self):
        cal=validate_calibration({"dbfs_low":-40,"dbfs_high":-20,"phone_low":55,"phone_high":75})
        self.assertAlmostEqual(calibrated_level(-40,cal),55)
        self.assertAlmostEqual(calibrated_level(-30,cal),65)
        self.assertAlmostEqual(calibrated_level(-20,cal),75)

    def test_processor_matching_phone_points(self):
        cal={"dbfs_low":-40,"dbfs_high":-20,"phone_low":55,"phone_high":75}
        p=LevelProcessor(gain=547,attack_s=.001,release_s=.001,calibration=cal)
        for db,expected in [(-40,55),(-30,65),(-20,75)]:
            signal=10**(db/20)
            p.reset()
            self.assertAlmostEqual(p.process(np.full(4410,signal),44100),expected,places=2)

    def test_halving_amplitude_is_not_halving_db(self):
        a=dbfs_from_rms(.10);b=dbfs_from_rms(.05)
        self.assertAlmostEqual(a-b, 20*math.log10(2),places=5)

    def test_calibration_rejects_narrow_range(self):
        with self.assertRaises(ValueError):
            validate_calibration({"dbfs_low":-30,"dbfs_high":-29,"phone_low":55,"phone_high":70})

    def test_calibration_rejects_reverse_phone_readings(self):
        with self.assertRaises(ValueError):
            validate_calibration({"dbfs_low":-40,"dbfs_high":-20,"phone_low":75,"phone_high":55})

    def test_calibration_is_monotonic_and_clamped(self):
        cal=validate_calibration({"dbfs_low":-40,"dbfs_high":-20,"phone_low":55,"phone_high":75})
        levels=[calibrated_level(x,cal) for x in range(-100,1)]
        self.assertEqual(levels,sorted(levels))
        self.assertTrue(all(0<=v<=100 for v in levels))

    def test_bad_calibration_cannot_be_loaded(self):
        with self.assertRaises(ValueError):
            LevelProcessor(calibration={"dbfs_low":0,"dbfs_high":0,"phone_low":50,"phone_high":60})

    def test_empty(self):
        p=LevelProcessor(gain=547)
        self.assertEqual(p.process(np.array([],dtype=float),44100),0)


if __name__=='__main__': unittest.main()
