import threading
import time
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError

from monitor import Motion, simulate, Handler, ThreadingHTTPServer, Feed


class Tests(unittest.TestCase):
    def test_motion(self):
        model = Motion()
        states = [model.update(simulate(i / 10)) for i in range(100)]
        self.assertEqual(states[:30], ["Learning"] * 30)
        self.assertEqual(states[30:50], ["Watching"] * 20)
        self.assertIn("Movement", states[50:90])

    def test_feed(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.feed = Feed()
            server.page = b"home"
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/"
                with urlopen(url) as response:
                    self.assertEqual(response.read(), b"home")
                with self.assertRaises(HTTPError) as error:
                    urlopen(Request(url, headers={"Host": "example.org"}))
                self.assertEqual(error.exception.code, 403)
                server.feed.latest = (time.monotonic() - 4, "Watching", b"old")
                with self.assertRaises(HTTPError) as error:
                    urlopen(url + "frame")
                self.assertEqual(error.exception.code, 503)
                server.feed.latest = None
                threading.Thread(target=server.feed.run, args=(None,), daemon=True).start()
                for _ in range(100):
                    if server.feed.latest:
                        break
                    time.sleep(.01)
                with urlopen(url + "frame") as response:
                    self.assertEqual(response.headers["Cache-Control"], "no-store")
                    self.assertTrue(response.read().startswith(bytes([255, 216])))
            finally:
                server.shutdown()
