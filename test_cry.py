import unittest

import numpy as np

import cry


class AudioTests(unittest.TestCase):
    def test_overlap_and_reset(self):
        scores = iter([.4, .5, .1])
        listener = cry.Listener(lambda samples: next(scores))
        self.assertEqual(listener.status(), "Audio unavailable")
        silence = np.zeros(cry.HOP, dtype=np.float32)
        for expected in ["Audio unavailable", "Audio unavailable", "Listening",
                         "Possible cry", "Listening"]:
            listener.accept(silence)
            self.assertEqual(listener.status(), expected)
        listener.latest = (-100, True)
        self.assertEqual(listener.status(), "Audio unavailable")

    def test_checksum(self):
        with self.assertRaises(ValueError):
            cry.verified(b"bad model")

    @unittest.skipUnless(cry.MODEL.exists(), "Optional weights missing")
    def test_silence(self):
        self.assertLess(cry.load()(np.zeros(cry.WINDOW, dtype=np.float32)), .3)
