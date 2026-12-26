"""Disposable storage fixtures. No live repositories or editor launches."""
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import storage as s
import publish_windows as pub


class StorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.game = self.root/"studio-game"
        self.data = self.root/"studio-game-data"
        self.wiki = self.root/"studio-game-wiki"
        self.work = self.root/"_worktrees"
        self.depot = self.data/"Builds"
        for p in (self.game, self.wiki):
            p.mkdir()
            s.git(p, "init", "-b", "main")
        self.depot.mkdir(parents=True)
        (self.data/"Logs").mkdir()
        s.save(self.wiki/"config.json", dict(name="StudioGame", slug="studio-game"))
        self.work.mkdir()
        self.write(self.game/"ProjectSettings/ProjectVersion.txt")
        self.write(self.game/".gitignore", "Library/\n")
        s.git(self.game, "add", ".")
        s.git(self.game, "-c", "user.name=Test", "-c", "user.email=t@example.org", "commit", "-m", "init")
        self.old = self.work/"studio-game-2"
        self.new = self.work/"studio-game-3"
        for dest in (self.old, self.new):
            s.git(self.game, "clone", "--no-hardlinks", str(self.game), str(dest))
            self.write(dest/"Library/Bee/code.o")
            self.write(dest/"Library/Private/saved.asset")
        self.write(self.old/"uncommitted.cs")
        self.age(self.old)
        stub = patch.object(s, "processes", return_value="")
        stub.start()
        self.addCleanup(stub.stop)

    def write(self, path, text="data"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf8")

    def age(self, path):
        old = time.time()-9*s.DAY
        for p in [*path.rglob("*"), path]:
            if p.is_file() and (p.stat().st_mode & 0o200) == 0:
                p.chmod(0o600)
            os.utime(p, (old, old))

    def test_selective_cache(self):
        info = s.report(self.game)
        row = info["clones"][0]
        self.assertEqual(row["eligible"], 4)
        self.assertFalse(row["review"])
        self.assertEqual(s.preferred(self.game), 3)
        self.assertTrue((self.old/"Library/Bee").is_dir())
        s.maintain(self.game, info, [self.old.name])
        self.assertFalse((self.old/"Library/Bee").exists())
        for path in (self.old/"Library/Private/saved.asset", self.old/"uncommitted.cs",
                     self.new/"Library/Bee/code.o", self.old/".git/HEAD"):
            self.assertTrue(path.is_file(), path)
        self.assertEqual(s.report(self.game)["history"][-1]["actions"][0][-1], 4)

    def test_busy_or_changed(self):
        info = s.report(self.game)
        with patch.object(s, "processes", return_value="unity_active"):
            with self.assertRaises(ValueError):
                s.maintain(self.game, info, [self.old.name])
        self.write(self.old/"Library/Bee/code.o", "more data")
        with self.assertRaises(ValueError):
            s.maintain(self.game, info, [self.old.name])
        self.assertTrue((self.old/"Library/Bee/code.o").exists())
        self.write(self.old/".git/unity-owner", "qa")
        self.age(self.old)
        self.assertIn("active", s.report(self.game)["clones"][0]["reasons"])

    def test_dry_run_and_boundaries(self):
        info = s.report(self.game)
        for key in ("../studio-game", self.new.name, "unknown"):
            with self.assertRaises(ValueError):
                s.maintain(self.game, info, [key])
        with self.assertRaises(ValueError):
            s.inside(self.work, self.work/".."/"studio-game")
        self.assertTrue((self.old/"Library/Bee/code.o").exists())
        self.assertEqual([s.pressure(n*s.GB) for n in (24,25,49,50,99,100)],
                         ["critical","low","low","watch","watch","normal"])

    def test_log_rotation(self):
        logs = self.data/"Logs"
        self.write(logs/"old.log", "sample"*400)
        self.age(logs)
        self.write(logs/"current.log")
        self.assertGreater(s.rotate(logs, 7, True), 0)
        self.assertEqual(s.gzip.open(logs/"old.log.gz").read(), b"sample"*400)
        self.assertTrue((logs/"current.log").is_file())

    def test_shared_report_stays_private(self):
        private = self.root/"profile"
        self.assertFalse(s.audit_folder(self.game, True).is_relative_to(self.game.parent))
        with patch.object(s, "profile_root", return_value=private):
            target = s.audit_folder(self.game, True)
            self.assertTrue(target.is_relative_to(private))
            s.save(target/"storage-history.json", [{"actions":[["cache","other-project",1000]]}])
            self.assertFalse(s.report(self.game)["history"])
            self.assertEqual(len(s.report(self.game, True)["history"]), 1)
            self.assertEqual(s.audit_folder(self.game, False), self.data/"Logs")
            self.assertFalse((self.wiki/"storage.html").exists())

    def test_foreign_or_reserved_clone(self):
        info = s.report(self.game)
        s.git(self.old, "remote", "set-url", "origin", str(self.new))
        self.assertIn("unknown", s.report(self.game)["clones"][0]["reasons"])
        with self.assertRaises(ValueError):
            s.maintain(self.game, info, [self.old.name])
        self.assertTrue((self.old/"Library/Bee/code.o").exists())
        self.write(self.new/".git/unity-owner", "qa")
        self.assertEqual(s.preferred(self.game), 4)
        with self.assertRaises(ValueError):
            s.preflight(self.game, 3)

    def test_queue_and_clean_slot(self):
        self.write(self.game.parent/"cola_editores_studio-game.txt", "qa running")
        self.assertFalse(any(c["eligible"] for c in s.report(self.game)["clones"]))
        self.write(self.old/"Library/SourceAssetDB")
        self.assertEqual(s.preferred(self.game), 3)

    def test_queue_per_clone(self):
        queue = self.game.parent/"cola_editores_studio-game.txt"
        self.write(queue, "2026-01-01T10:00:00 ceo 0001 pruebas en curso (studio-game-3)\n")
        self.assertTrue(s.last_queue(self.game, self.new))
        self.assertFalse(s.last_queue(self.game, self.old))
        self.assertTrue(s.last_queue(self.game, self.game))
        self.write(queue, "2026-01-01T10:00:00 ceo 0001 pruebas en curso (studio-game-3)\n"
                          "2026-01-01T10:01:00 codex 0002 arte en curso (studio-game-2)\n"
                          "2026-01-01T10:05:00 ceo 0001 pruebas terminado OK (studio-game-3)\n")
        self.assertFalse(s.last_queue(self.game, self.new))
        self.assertTrue(s.last_queue(self.game, self.old))
        self.write(queue, "2026-01-01T10:00:00 ceo 0001 pruebas en curso (studio-game-3)\n"
                          "2026-01-01T10:05:00 ceo 0001 pruebas terminado FALLO\n")
        self.assertFalse(s.last_queue(self.game, self.game))

    def test_verified_archives(self):
        trial = self.root/"trial"
        for key in ("StudioGame.exe","UnityPlayer.dll","StudioGame_Data/globalgamemanagers"):
            self.write(trial/key)
        for n in range(1,6):
            pub.archive_player(self.depot/f"{n:04d}", "StudioGame", n, f"{n:07x}", trial, None)
        s.save(self.wiki/"windows.json", {"number":"0002"})
        now = time.time()
        for n in range(1,6):
            os.utime(self.depot/f"{n:04d}"/"BUILD.json", (now+n, now+n))
        rows = s.report(self.game)["builds"]
        self.assertEqual([r["number"] for r in rows if r["eligible"]], ["0001"])
        self.assertFalse(any(r["eligible"] for r in s.releases(self.wiki, self.depot,
            dict(name="StudioGame"), dict(s.DEFAULTS, pins=["0001"]))))
        s.change_release(self.depot, "StudioGame", "0001", False)
        self.assertEqual(len(list((self.depot/"0001").iterdir())), 2)
        s.change_release(self.depot, "StudioGame", "0001", True)
        pub.verify(self.depot/"0001", "StudioGame", 1)
        # Without old archives: the three newest, the current one and the pinned ones stay. So does what is not a build.
        self.write(self.depot/"Play.lnk")
        s.save(self.game/"Tools/batch/storage.json", dict(keep_archives=0, pins=["0001"]))
        s.maintain(self.game, {"clones": []}, [], after_build=True)
        self.assertEqual(len([p for p in self.depot.iterdir() if p.name.isdigit()]), 5)
        s.save(self.wiki/"windows.json", {"number":"0005"})
        s.maintain(self.game, {"clones": []}, [], after_build=True)
        self.assertEqual(sorted(p.name for p in self.depot.iterdir()), ["0001", "0003", "0004", "0005", "Play.lnk"])
        self.write(self.depot/"0001/personal.txt")
        with self.assertRaises(ValueError):
            s.drop_release(self.depot, "StudioGame", "0001")
        with self.assertRaises(ValueError):
            s.change_release(self.depot, "StudioGame", "0001", False)
        self.assertTrue((self.depot/"0001/personal.txt").exists())


if __name__ == "__main__":
    unittest.main()
