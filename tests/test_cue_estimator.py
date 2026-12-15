"""BlendshapeCueEstimator: rough facial cue estimates for the camera page."""

import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from emotion_ai import BlendshapeCueEstimator  # noqa: E402
from emotion_ai.core import CUE_CONFIDENCE_CAP  # noqa: E402


def est(blendshapes, coverage_frames=None, baseline=None):
    frame = BlendshapeCueEstimator.cue_frame(blendshapes, baseline)
    frames = coverage_frames if coverage_frames is not None else [frame] * 30
    return BlendshapeCueEstimator.estimate(BlendshapeCueEstimator.summarize(frames, 3.0))


def by_key(result):
    return {e["key"]: e for e in result["estimates"]}


class TestCueEstimator(unittest.TestCase):
    def test_neutral_face_shows_nothing(self):
        r = est({})
        self.assertTrue(all(e["level"] == "not seen" and e["confidence"] == 0.0 for e in r["estimates"]))
        self.assertFalse(r["strong_signal"])

    def test_pain_pattern_is_clear_and_capped(self):
        r = est({"browDownLeft": 0.7, "browDownRight": 0.7, "eyeSquintLeft": 0.8, "eyeSquintRight": 0.8,
                 "noseSneerLeft": 0.6, "noseSneerRight": 0.6, "eyeBlinkLeft": 0.3, "eyeBlinkRight": 0.3})
        pain = by_key(r)["pain"]
        self.assertEqual(pain["level"], "clear")
        self.assertLessEqual(pain["confidence"], CUE_CONFIDENCE_CAP)
        self.assertTrue(r["strong_signal"])

    def test_smile_damps_the_pain_estimate(self):
        base = {"browDownLeft": 0.4, "browDownRight": 0.4, "cheekSquintLeft": 0.7, "cheekSquintRight": 0.7}
        plain = by_key(est(base))["pain"]["score"]
        smiling = by_key(est({**base, "mouthSmileLeft": 0.9, "mouthSmileRight": 0.9}))["pain"]["score"]
        self.assertLess(smiling, plain)

    def test_sad_pattern(self):
        r = by_key(est({"browInnerUp": 0.8, "browDownLeft": 0.3, "browDownRight": 0.3,
                        "mouthFrownLeft": 0.6, "mouthFrownRight": 0.6}))
        self.assertEqual(r["sad"]["level"], "clear")

    def test_baseline_subtracts_resting_face(self):
        resting = BlendshapeCueEstimator.cue_frame({"browDownLeft": 0.5, "browDownRight": 0.5})
        r = est({"browDownLeft": 0.5, "browDownRight": 0.5}, baseline=resting)
        self.assertTrue(all(e["score"] == 0.0 for e in r["estimates"]))

    def test_low_face_coverage_lowers_confidence(self):
        frame = BlendshapeCueEstimator.cue_frame({"browDownLeft": 0.9, "browDownRight": 0.9,
                                                  "eyeSquintLeft": 0.9, "eyeSquintRight": 0.9,
                                                  "mouthPressLeft": 0.9, "mouthPressRight": 0.9})
        full = by_key(est({}, coverage_frames=[frame] * 30))["tense"]
        partial = est({}, coverage_frames=[frame] * 10 + [None] * 20)
        self.assertLess(by_key(partial)["tense"]["confidence"], full["confidence"])
        self.assertFalse(partial["strong_signal"])

    def test_blink_rate(self):
        open_f = BlendshapeCueEstimator.cue_frame({})
        shut = BlendshapeCueEstimator.cue_frame({"eyeBlinkLeft": 0.9, "eyeBlinkRight": 0.9})
        frames = ([open_f] * 5 + [shut] * 2) * 3
        self.assertEqual(BlendshapeCueEstimator.summarize(frames, 6.0)["blinks_per_min"], 30.0)

    def test_heavy_eyes_read_as_tired_without_triggering_help(self):
        shut = BlendshapeCueEstimator.cue_frame({"eyeBlinkLeft": 0.9, "eyeBlinkRight": 0.9})
        open_ = BlendshapeCueEstimator.cue_frame({})
        summary = BlendshapeCueEstimator.summarize([shut] * 20 + [open_] * 40, 60.0)
        self.assertAlmostEqual(summary["perclos"], 0.3333, places=4)
        r = BlendshapeCueEstimator.estimate(summary)
        tired = by_key(r)["tired"]
        self.assertEqual(tired["level"], "slight")
        self.assertFalse(r["strong_signal"])

    def test_model_file_lists_a_source_for_every_estimate(self):
        from emotion_ai.core import CUE_MODEL

        for key, rule in CUE_MODEL["estimates"].items():
            self.assertIn(rule["source"], CUE_MODEL["sources"], key)
            for term in rule["terms"]:
                for cue in term:
                    self.assertTrue(cue in CUE_MODEL["blendshapes"] or cue == "perclos", cue)


if __name__ == "__main__":
    unittest.main()
