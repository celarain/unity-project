"""Regression checks with disposable Win64 players. No Unity or personal saves."""
from contextlib import redirect_stderr
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from publish_windows import publish, read


class PublishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.game = base/"sample"
        self.wiki = base/"sample-wiki"
        self.wiki.mkdir()
        (self.wiki/"config.json").write_text('{"name":"Sample","slug":"sample"}', "utf8")
        self.manifest = self.wiki/"windows.json"
        self.manifest.write_text('{"clip":"previous.mp4"}', "utf8")
        self.builds = base/"sample-data/Builds"
        self.builds.mkdir(parents=True)
        self.player = base/"player"
        self.latest = self.builds/"latest"
        for key in ["Sample.exe", "UnityPlayer.dll", "Sample_Data/globalgamemanagers",
                    "Sample_BackUpThisFolder_ButDontShipItWithYourGame/x.txt", "a.pdb"]:
            path = self.player/key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"first")

    def build(self, n=1, skip=False):
        return publish(self.game, n, f"{n:07x}", self.player, no_latest=skip)

    def test_numbered_immutable_and_recovery(self):
        self.assertEqual(self.build(), 0)
        first = self.builds/"0001"
        self.assertEqual((self.latest/"FROM.txt").read_text().strip(), str(first))
        self.assertFalse(any(self.latest.glob("*DontShip*")))
        self.assertFalse((first/"a.pdb").exists())
        (self.player/"Sample.exe").write_bytes(b"second")
        with self.assertRaisesRegex(ValueError, "already in use"):
            self.build()
        self.assertEqual(self.build(2, True), 0)
        self.assertEqual((self.latest/"Sample.exe").read_bytes(), b"first")
        self.assertEqual(read(self.manifest)["number"], "0001")
        self.assertEqual(publish(self.game, 2), 0)
        self.assertEqual((first/"Sample.exe").read_bytes(), b"first")
        self.assertEqual((self.latest/"Sample.exe").read_bytes(), b"second")
        self.assertEqual(read(self.manifest)["clip"], "previous.mp4")
        self.assertEqual(publish(self.game, 2, verify_only=True), 0)
        self.assertEqual(publish(self.game, 1, no_latest=True, verify_only=True), 0)

    def test_bad_player_and_invalid_card(self):
        for n in (0, -1, 10000):
            with self.assertRaises(ValueError):
                self.build(n)
        (self.player/"UnityPlayer.dll").unlink()
        with self.assertRaisesRegex(ValueError, "UnityPlayer"):
            self.build()
        self.assertEqual(list(self.builds.iterdir()), [])

    def test_locked_latest_and_rollback(self):
        self.build()
        before = self.manifest.read_bytes()
        (self.player/"Sample.exe").write_bytes(b"second")
        with redirect_stderr(StringIO()):
            if os.name == "nt":
                with (self.latest/"Sample.exe").open("rb") as held:
                    self.assertEqual(self.build(2), 3)
                    self.assertEqual(held.read(), b"first")
            else:
                with patch("publish_windows.ensure_idle", side_effect=PermissionError()):
                    self.assertEqual(self.build(2), 3)
            self.assertTrue((self.builds/"0002/Sample.exe").is_file())
            with patch.object(Path, "replace", side_effect=OSError("wiki busy")):
                self.assertEqual(publish(self.game, 2), 3)
        self.assertEqual((self.latest/"Sample.exe").read_bytes(), b"first")
        self.assertEqual(before, self.manifest.read_bytes())
        self.assertEqual(publish(self.game, 2), 0)

    def test_damaged_and_unmanaged_files(self):
        self.build()
        self.build(2, True)
        with redirect_stderr(StringIO()):
            extra = self.latest/"personal.txt"
            extra.write_bytes(b"preserve")
            self.assertEqual(publish(self.game, 2), 3)
            self.assertEqual(extra.read_bytes(), b"preserve")
            extra.unlink()
            (self.builds/"0002/UnityPlayer.dll").write_bytes(b"broken")
            self.assertEqual(publish(self.game, 2), 3)
        self.assertEqual(publish(self.game, 1, verify_only=True), 0)


if __name__ == "__main__":
    unittest.main()
