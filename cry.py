"""Optional, offline audio inference. Run directly once to fetch the weights."""
import hashlib

import time
from pathlib import Path
from urllib.request import urlopen

import numpy as np

MODEL = Path(__file__).with_name("yamnet.onnx")
URL = ("https://huggingface.co/mydubber-org/yamnet-onnx/resolve/"
       "fc1697c7001385c7aead5a7411cf0474a4812a5d/yamnet.onnx")
DIGEST = "844ee869ca5426d12c6aa1876280c40099487bda74827da1ccbeeaffbe7143dd"
RATE = 16000
WINDOW = 15600
HOP = 7680


def verified(data):
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected YAMNet checksum")
    return data


def load():
    import onnxruntime as ort
    if not MODEL.exists():
        raise SystemExit("Run python cry.py first to install YAMNet.")
    session = ort.InferenceSession(verified(MODEL.read_bytes()),
                                   providers=["CPUExecutionProvider"])
    name = session.get_inputs()[0].name

    def score(samples):
        # AudioSet class 20, Baby cry, infant cry.
        return float(session.run(None, {name: samples})[0][0, 20])
    return score


class Listener:
    latest = None

    def __init__(self, score):
        self.score = score
        self.samples = np.empty(0, dtype=np.float32)
        self.hits = 0

    def accept(self, block):
        self.samples = np.concatenate((self.samples, block))
        while len(self.samples) >= WINDOW:
            value = self.score(self.samples[:WINDOW])
            self.samples = self.samples[HOP:]
            self.hits = self.hits + 1 if value >= .3 else 0
            self.latest = (time.monotonic(), self.hits >= 2)

    def status(self):
        result = self.latest
        if not result or time.monotonic() - result[0] > 2:
            return "Audio unavailable"
        return "Possible cry" if result[1] else "Listening"

    def run(self):
        import sounddevice as sd
        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32") as stream:
            while True:
                data, overflow = stream.read(HOP)
                if overflow:
                    self.samples = np.empty(0, dtype=np.float32)
                    self.hits = 0
                    self.latest = None
                self.accept(data[:, 0])


if __name__ == "__main__":
    with urlopen(URL, timeout=60) as response:
        MODEL.write_bytes(verified(response.read()))
    print("Verified YAMNet installed.")
