"""Offline upgrade checks for the standalone Windows launcher."""
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from live import launch
from make_windows import script


class TestUpgrade(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "EnotNavigator"
        self.root.mkdir()
        self.old = self.root / "session-v1.json"
        self.session = dict(port=12345, key="/" + "a" * 32 + "/")
        launch.write_json(self.old, self.session)

    def test_reject_v1_ping_even_with_valid_session(self):
        with patch.object(launch.http.client, "HTTPConnection") as connection, \
                patch.object(launch, "launch_url") as opened:
            response = connection.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b"EnotLiveV1"
            self.assertFalse(launch.resume(self.old))
            opened.assert_not_called()

    def test_packaged_upgrade_and_reopen(self):
        app = {"__name__": "portable"}
        exec(script(), app)
        self.assertEqual(app["PAGE"], launch.PAGE)
        opened = []
        app["launch_url"] = opened.append
        folder = self.root / "v4.1"
        active = folder / "session.json"
        view = dict(sha="a"*40, cards=[["A"]], dirs=[], course={}, log=[], goals=[],
                    exchanges=[], mode="git")
        legacy = dict(schema=1, checked=100, view=view)
        launch.write_json(self.root / "last-good-v1.json", legacy)

        def check_server(server):
            self.assertEqual(server.monitor.folder, folder)
            self.assertEqual(server.monitor.snapshot()["data"], expected)
            self.assertEqual(server.monitor.snapshot()["error"], "starting")
            url = "http://" + server.host + server.key
            self.assertEqual(opened, [url])
            # A second double-click should reach this exact instance over loopback.
            thread = threading.Thread(target=server.serve_forever, args=(.01,), daemon=True)
            thread.start()
            try:
                with patch.dict(app, LocalPage=self.fail):
                    app["run"]()
                self.assertEqual(opened, [url, url])
            finally:
                server.shutdown()
                thread.join()
                server.seen = float("-inf")

        with patch.dict(os.environ, LOCALAPPDATA=str(self.root.parent)), patch("os.chdir"), \
                patch.object(app["LocalPage"], "handle_request", check_server):
            expected = legacy
            app["run"]()
            self.assertFalse(active.exists())
            expected = dict(legacy, checked=200)
            launch.write_json(folder / "last-good-v1.json", expected)
            opened.clear()
            app["run"]()
        self.assertEqual(launch.read_json(self.old), self.session)
        self.assertEqual(launch.read_json(self.root / "last-good-v1.json"), legacy)
        self.assertFalse(active.exists())
