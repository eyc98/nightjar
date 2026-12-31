import argparse
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np


class Motion:
    """Learn a per-pixel Gaussian mixture and debounce foreground changes."""
    def __init__(self):
        self.model = cv2.createBackgroundSubtractorMOG2(
            history=240, varThreshold=24, detectShadows=False)
        self.frames = self.streak = 0

    def update(self, frame):
        small = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
        mask = self.model.apply(cv2.GaussianBlur(small, (5, 5), 0))
        self.frames += 1
        if self.frames <= 30:
            return "Learning"
        self.streak = self.streak + 1 if cv2.countNonZero(mask) > mask.size * .015 else 0
        return "Movement" if self.streak >= 3 else "Watching"


def simulate(t):
    frame = np.full((360, 640, 3), (69, 48, 29), np.uint8)
    x = 115 + int(410 * min(1, max(0, (t % 12 - 5) / 4)))
    cv2.circle(frame, (x, 180), 53, (168, 219, 252), -1)
    cv2.putText(frame, "SIMULATION", (22, 332), cv2.FONT_HERSHEY_SIMPLEX,
                .6, (230, 230, 230), 1, cv2.LINE_AA)
    return frame


class Feed:
    latest = None

    def run(self, index):
        while True:
            camera = None
            try:
                if index is not None:
                    camera = cv2.VideoCapture(index)
                model = Motion()
                start = time.monotonic()
                while True:
                    now = time.monotonic()
                    if camera is None:
                        frame = simulate(now - start)
                    else:
                        ok, frame = camera.read()
                        if not ok:
                            break
                    state = model.update(frame)
                    ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    if not ok:
                        break
                    self.latest = (now, state, jpg.tobytes())
                    time.sleep(max(0, .1 - (time.monotonic() - now)))
            except cv2.error as error:
                print(error)
            finally:
                self.latest = None
                if camera is not None:
                    camera.release()
            time.sleep(3)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return self.send_error(403)
        state = None
        if self.path == "/":
            body = self.server.page
            mime = "text/html; charset=utf-8"
        elif self.path == "/audio":
            listener = getattr(self.server, "listener", None)
            body = (listener.status() if listener else "Microphone off").encode()
            mime = "text/plain"
        elif self.path == "/frame":
            snapshot = self.server.feed.latest
            if not snapshot or time.monotonic() - snapshot[0] > 2:
                return self.send_error(503)
            _, state, body = snapshot
            mime = "image/jpeg"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src blob:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        if state:
            self.send_header("X-Activity", state)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def serve(index=None, port=8765, mic=False):
    page = Path(__file__).with_name("index.html").read_bytes()
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.page = page.replace(b"@SOURCE@", b"Simulation" if index is None else b"Local camera")
        if mic:
            from cry import Listener, load
            server.listener = Listener(load())
            threading.Thread(target=server.listener.run, daemon=True).start()
        server.feed = Feed()
        threading.Thread(target=server.feed.run, args=(index,), daemon=True).start()
        print(f"Open http://127.0.0.1:{server.server_port}/  |  Ctrl+C to stop", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", type=int, help="Webcam index, omit for simulation")
    parser.add_argument("--mic", action="store_true", help="Analyze the real default microphone even in simulation")
    args = parser.parse_args()
    serve(args.camera, mic=args.mic)
