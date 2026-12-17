"""Exercise private publication with simulated GitHub and local bare repositories."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sync_private as backup


class PrivateSyncTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.game, self.wiki, self.data = (root / ("sample" + s) for s in ("", "-wiki", "-data"))
        self.data.mkdir()
        (self.data / "secret.zip").write_bytes(b"local only")
        self.git = backup.git
        self.bare = {}
        self.metadata = {}
        self.creations = []
        env = patch.dict(os.environ, GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_GLOBAL=os.devnull,
                         GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="0")
        env.start()
        self.addCleanup(env.stop)
        for repo in (self.game, self.wiki):
            repo.mkdir()
            self.git(repo, "init", "-q", "-b", "main")
            self.bare[repo] = root / (repo.name + ".git")
            self.git(root, "init", "-q", "--bare", "-b", "main", str(self.bare[repo]))
            key = "test/" + repo.name
            self.metadata[key] = dict(private=True, visibility="private", full_name=key)
        (self.game / "ProjectSettings").mkdir()
        (self.game / "ProjectSettings/ProjectVersion.txt").write_text("test")
        (self.wiki / "config.json").write_text(json.dumps({"slug": "sample"}))
        for repo in self.bare:
            self.git(repo, "add", "config.json" if repo == self.wiki else "ProjectSettings")
            self.commit(repo)
        for mock in (patch.object(backup, "github", self.api), patch.object(backup, "git", self.redirect),
                     patch.object(backup, "protocol", return_value="ssh")):
            mock.start()
            self.addCleanup(mock.stop)

    def commit(self, repo):
        self.git(repo, "-c", "user.name=Test", "-c", "user.email=t@example.org",
                 "commit", "-qm", "test")

    def api(self, path, *args):
        if path == "user":
            return {"login": "test"}
        if path == "user/repos":
            self.assertEqual(args[-1], "private=true")
            key = "test/" + args[3].removeprefix("name=")
            self.creations.append(key)
            return self.metadata[key]
        return self.metadata[path.removeprefix("repos/")]

    def redirect(self, repo, *args):
        self.assertIn(repo, self.bare)
        if "push" in args or "ls-remote" in args:
            args = [str(self.bare[repo]) if arg == "origin" else arg for arg in args]
        return self.git(repo, *args)

    def test_create_then_update(self):
        backup.sync(self.game)
        (self.wiki / "card.txt").write_text("final")
        self.git(self.wiki, "add", "card.txt")
        self.commit(self.wiki)
        (self.game / "untracked.txt").write_text("private draft")
        backup.sync(self.game)
        self.assertEqual(self.creations, ["test/sample", "test/sample-wiki"])
        for repo, bare in self.bare.items():
            self.assertEqual(self.git(bare, "rev-parse", "main"), self.git(repo, "rev-parse", "main"))
        self.assertFalse((self.data / ".git").exists())
        self.assertIn("untracked.txt", self.git(self.game, "status", "--porcelain"))

    def test_reject_public_before_any_push(self):
        self.metadata["test/sample-wiki"].update(private=False, visibility="public")
        with self.assertRaises(ValueError):
            backup.sync(self.game)
        self.assertFalse(self.git(self.bare[self.game], "branch", "--list"))

    def test_reject_different_push_destination(self):
        self.git(self.game, "remote", "add", "origin", "git@github.com:test/sample.git")
        self.git(self.game, "remote", "set-url", "--push", "origin", "git@github.com:someone/other.git")
        with self.assertRaises(ValueError):
            backup.sync(self.game)
        self.assertFalse(self.creations)

    def test_reject_data(self):
        with self.assertRaises(ValueError):
            backup.sync(self.data)
        self.assertFalse(self.creations)


if __name__ == "__main__":
    unittest.main()
