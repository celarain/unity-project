"""Turns and deliveries with a make-believe editor, game and Deck, in a disposable folder. Windows only.
No Unity, no saves of anyone and nothing on the screen. Writes one registry key of its own and removes it."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import winreg

import deliver
import hidden
import turn

CSC = Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
KEY = r"Software\UnityProjectTests\Sample"
# One program for both parts. What it does comes from mode.txt, in the commit that is being built.
FAKE = r'''
using System; using System.IO; using System.Runtime.InteropServices; using System.Text; using System.Threading; using Microsoft.Win32;
class Fake {
  [DllImport("user32.dll")] static extern IntPtr GetThreadDesktop(uint id);
  [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern bool GetUserObjectInformationW(IntPtr h, int what, StringBuilder text, int size, out int need);
  static string[] a;
  static string Arg(string name) { int i = Array.IndexOf(a, name); return i < 0 ? null : a[i+1]; }
  static int Main(string[] args) {
    a = args; string log = Arg("-logFile");
    if (Arg("-projectPath") != null) {
      string project = Arg("-projectPath"), mode = File.ReadAllText(project+"\\mode.txt").Trim();
      File.WriteAllText(log, mode == "compile" ? "Assets/A.cs(1,1): error CS1002: ; expected" : "fine");
      File.WriteAllText(project+"\\mode.txt", "rewritten by the editor");
      if (Arg("-testResults") != null) {
        File.WriteAllText(Arg("-testResults"), "<test-run result='Passed' passed='3' failed='0'/>"); return 0; }
      string exe = Arg("-buildWindows64Player"), dir = Path.GetDirectoryName(exe), data = exe.Substring(0, exe.Length-4)+"_Data";
      Directory.CreateDirectory(data); File.Copy(System.Reflection.Assembly.GetEntryAssembly().Location, exe);
      File.WriteAllText(dir+"\\UnityPlayer.dll", "x"); File.WriteAllText(data+"\\globalgamemanagers", "x");
      File.WriteAllText(data+"\\app.info", "UnityProjectTests\nSample"); File.WriteAllText(data+"\\mode.txt", mode); return 0; }
    string me = System.Reflection.Assembly.GetEntryAssembly().Location, how = File.ReadAllText(me.Substring(0, me.Length-4)+"_Data\\mode.txt").Trim();
    var desk = new StringBuilder(200); int need; GetUserObjectInformationW(GetThreadDesktop(GetCurrentThreadId()), 2, desk, 400, out need);
    string save = Arg("-saves")+"\\save.txt", text = "desktop "+desk+"\n";
    using (var key = Registry.CurrentUser.CreateSubKey(@"Software\UnityProjectTests\Sample")) { key.SetValue("window", 1280); key.SetValue("added", 1); }
    if (how == "hang") Thread.Sleep(60000);
    if (how == "throws") text += "NullReferenceException: Object reference not set\n";
    if (Arg("-playtest") == "new") { if (how != "forgets") File.WriteAllText(save, how); }
    else if (!File.Exists(save)) return 4; else text += "continues "+File.ReadAllText(save)+"\n";
    File.WriteAllText(log, text); return 0; } }
'''
DECK = '''
import sys
from pathlib import Path
from types import SimpleNamespace
HOST_FILE, PINNED = Path(__file__).with_name("host"), "deck"
def ssh(host, *cmd, **kw):
    with open(Path(__file__).with_name("calls"), "a") as f: f.write(" ".join(cmd)+"\\n")
    here = Path(__file__).parent
    bad = (here/"off").exists() or "pgrep" in cmd[0] and (here/"playing").exists() or "! -e" in cmd[0] and (here/"changed").exists()
    return SimpleNamespace(returncode=int(bad))
if __name__ == "__main__":
    Path(__file__).with_name("sent").write_text(" ".join(sys.argv[1:]))
'''


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.game, self.data = self.root/"sample", self.root/"sample-data"
        for path in (self.game/"ProjectSettings", self.game/"Tools/batch/player", self.data/"Builds", self.data/"Logs",
                     self.root/"sample-wiki", self.root/"deck/scripts"):
            path.mkdir(parents=True)
        (self.root/"sample-wiki/config.json").write_text('{"name":"Sample","slug":"sample"}')
        (self.game/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 1.0\n")
        (self.game/"Tools/batch/player/CREDITS.txt").write_text("thanks")
        how = json.loads((deliver.SKILL/"assets/playtest.json").read_text())
        for step in how["steps"]:
            step["seconds"] = 5
        how["deck"] = "~/Games/sample saves"
        (self.game/"Tools/batch/playtest.json").write_text(json.dumps(how))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        editor = self.root/"FakeEditor.exe"
        source = self.root/"fake.cs"
        source.write_text(FAKE)
        subprocess.run([CSC, "/nologo", "/target:winexe", f"/out:{editor}", source], check=True, capture_output=True)
        home = self.root/"home"
        script = home/".claude/skills/steam-deck/scripts/deck.py"
        script.parent.mkdir(parents=True)
        script.write_text(DECK)
        self.deck = script.parent
        self.seen = dict(free=32, editors=[], game="", own="")
        for one in (patch.dict(os.environ, UNITY_EDITOR=str(editor)), patch.object(turn, "machine", lambda root: dict(self.seen)),
                    patch.object(Path, "home", lambda: home), patch.object(deliver, "SKILL", self.fake_skill())):
            one.start()
            self.addCleanup(one.stop)
        self.addCleanup(self.forget)

    def fake_skill(self):
        """The real assets, away from the real steam-deck skill that may live beside this one."""
        skill = self.root/"skills/unity-project"
        shutil.copytree(deliver.SKILL/"assets", skill/"assets", ignore=shutil.ignore_patterns("unity"))
        return skill

    def forget(self):
        for key in (KEY, KEY.rsplit("\\", 1)[0]):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
            except FileNotFoundError:
                pass

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.game), *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, mode):
        (self.game/"mode.txt").write_text(mode)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", mode)
        return self.git("rev-parse", "HEAD")

    def deliver(self, *args):
        self.out = StringIO()
        with redirect_stdout(self.out), redirect_stderr(self.out):
            try:
                return deliver.main([str(self.game), *map(str, args)])
            except SystemExit as stop:
                return stop.code

    def latest(self):
        return json.loads((self.data/"Builds/latest/BUILD.json").read_text())

    def test_from_commit_to_deck(self):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            winreg.SetValueEx(key, "window", 0, winreg.REG_DWORD, 3440)
        self.assertEqual(self.deliver(self.commit("first"), "feature"), 0, self.out.getvalue())
        self.assertEqual((self.latest()["number"], self.latest()["version"]), ("0010", "0.0010"))
        self.assertTrue((self.data/"Builds/latest/CREDITS.txt").is_file())
        self.assertIn("skipped: save from the previous version", self.out.getvalue())
        self.assertIn("desktop "+hidden.DESKTOP, (self.data/"Playtest/run/new-game.log").read_text())
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            self.assertEqual(winreg.QueryValueEx(key, "window")[0], 3440)
            self.assertEqual(winreg.QueryInfoKey(key)[1], 1)
        self.assertIn("Steam Deck sent", self.out.getvalue())
        self.assertIn("--build "+str(self.data/"Builds/latest")+" --apply", (self.deck/"sent").read_text())
        calls = (self.deck/"calls").read_text()
        for part in ("[S]ample", "cp -a", "diff -r", "Games/Sample/BUILD.json"):
            self.assertIn(part, calls)
        # With the game open there nothing is sent. Asked again, the PC stays as it is and the Deck gets it.
        (self.deck/"sent").unlink()
        (self.deck/"playing").touch()
        self.assertEqual(self.deliver("--install", 10), 0, self.out.getvalue())
        self.assertIn("the game is open there", self.out.getvalue())
        self.assertFalse((self.deck/"sent").exists())
        (self.deck/"playing").unlink()
        (self.deck/"changed").touch()
        with (self.data/"Builds/latest/Sample.exe").open("rb"):
            self.assertEqual(self.deliver("--install", 10), 0, self.out.getvalue())
        self.assertTrue((self.deck/"sent").exists())
        self.assertIn("CHECK IT: its saves", self.out.getvalue())
        # The next one opens the saves of the first. The clone was left clean, with what the editor changed in a patch.
        (self.deck/"off").touch()
        self.assertEqual(self.deliver(self.commit("second"), "fix"), 0, self.out.getvalue())
        self.assertEqual(self.latest()["version"], "0.0011")
        self.assertIn("continues first", (self.data/"Playtest/run/save-from-the-previous-version.log").read_text())
        self.assertIn("not sent: it is off", self.out.getvalue())
        self.assertTrue(list((self.data/"Logs").glob("unity-changes-*.patch")))
        # A bad build of any kind leaves the second one in place, and its number is spent.
        for mode, why in (("compile", "error CS1002"), ("throws", "NullReferenceException"), ("forgets", "nothing saved"),
                          ("hang", "did not finish in time")):
            self.assertEqual(self.deliver(self.commit(mode), "fix"), 1, mode)
            self.assertIn(why, self.out.getvalue())
            self.assertEqual(self.latest()["version"], "0.0011")
        self.assertEqual([p.name for p in (self.data/"Builds/.failed").iterdir()], ["0015"])
        good = self.commit("third")
        with (self.data/"Builds/latest/Sample.exe").open("rb"):
            self.assertEqual(self.deliver(good, "fix"), 3, self.out.getvalue())
        self.assertEqual(self.latest()["version"], "0.0011")
        self.assertEqual(self.deliver("--install", 16), 0, self.out.getvalue())
        self.assertEqual(self.latest()["version"], "0.0016")
        self.assertEqual(self.deliver(good, "suite"), 0, self.out.getvalue())
        self.assertIn("3 passed", self.out.getvalue())
        state = json.loads((self.root/"_worktrees/.turns/queue.json").read_text())
        self.assertEqual((state["inside"], state["order"]), ({}, []))
        # Without its own folder the test would use the player's saves.
        (self.game/"Tools/batch/playtest.json").write_text('{"steps":[{"name":"new game"}]}')
        self.assertEqual(self.deliver(self.commit("unsafe"), "fix"), 1)
        self.assertIn("own saves", self.out.getvalue())
        self.assertEqual((self.data/"version.txt").read_text().strip(), "16")

    def test_gives_way_to_the_user(self):
        """Their own game stops the test, which starts again later. Any other game stops everything."""
        looks = []

        def machine(root):
            begun = (self.data/"Playtest/run/saves").is_dir() and not looks
            looks.extend(["once"]*begun)
            return dict(self.seen, own="Sample" if begun else "")
        with patch.object(turn, "machine", machine):
            self.assertEqual(self.deliver(self.commit("first"), "fix"), 0, self.out.getvalue())
        self.assertIn("starts again", self.out.getvalue())
        self.assertEqual(self.latest()["version"], "0.0001")
        with patch.object(deliver, "build", lambda *a: shutil.copytree(self.data/"Builds/0001", self.data/"Builds/0002") and 2):
            self.seen["game"] = "Chess"
            self.assertEqual(self.deliver("HEAD", "fix"), hidden.STOPPED)
        self.assertEqual(self.latest()["version"], "0.0001")

    def test_tests_run_under_another_name(self):
        file = self.game/"ProjectSettings/ProjectSettings.asset"
        file.write_bytes(b"a\r\n  productName: My Park\r\nb")
        with deliver.renamed(self.game):
            self.assertIn(b"productName: My Park-tests\r\n", file.read_bytes())
        self.assertEqual(file.read_bytes(), b"a\r\n  productName: My Park\r\nb")

    def test_nothing_opens_beside_a_game(self):
        ran = self.root/"ran"
        code = hidden.run([sys.executable, "-c", "import sys; open(sys.argv[1], 'w')", ran], stop=lambda: "a game")
        self.assertEqual((code, ran.exists()), (hidden.STOPPED, False))

    def test_everything_stops_when_a_game_opens(self):
        began = time.time()
        looks = iter(["", "", "a game"])
        code = hidden.run([sys.executable, "-c", "import time; time.sleep(60)"], stop=lambda: next(looks))
        self.assertEqual(code, hidden.STOPPED)
        self.assertLess(time.time()-began, 20)

    def test_run_gives_the_clone_and_releases(self):
        clone = self.root/"_worktrees/sample-2"
        with patch.object(sys, "argv", ["turn.py", "run", str(self.game), "0042", "--", sys.executable, "-c",
                          "import sys,pathlib; pathlib.Path(sys.argv[1]).write_text(sys.argv[2])", str(self.root/"ran"), "{clone}"]):
            self.assertEqual(turn.main(), 0)
        self.assertEqual((self.root/"ran").read_text(), str(clone))
        lines = (self.root/"cola_editores_sample.txt").read_text().splitlines()
        self.assertIn("0042 running (sample-2)", lines[0])
        self.assertIn("0042 finished OK (sample-2)", lines[1])


class TurnTests(unittest.TestCase):
    def setUp(self):
        self.state = dict(inside={}, order=[], seen={}, played=0)
        self.seen = dict(free=32, editors=[], game="", own="")
        self.now = 10**6

    def ask(self, key, *clones, **seen):
        got, why = turn.decide(self.state, key, clones or [key.split("/")[0]+"-2"], {**self.seen, **seen}, self.now)
        return bool(got), why

    def test_three_editors_from_any_game(self):
        self.assertTrue(self.ask("park/1")[0])
        self.assertFalse(self.ask("park/2")[0])                     # its only clone is taken
        self.assertTrue(self.ask("moon/1")[0])
        self.assertEqual({t["lane"] for t in self.state["inside"].values()}, {0, 1})
        self.now += turn.GROWING
        self.assertIn("memory", self.ask("reef/1", free=11)[1])     # the third needs its own share free too
        self.assertTrue(self.ask("reef/1", free=13)[0])
        self.assertEqual({t["lane"] for t in self.state["inside"].values()}, {0, 1, 2})
        self.assertIn("open already", self.ask("cove/1")[1])
        self.assertTrue(self.ask("park/1")[0])                      # asking again keeps the turn
        self.state["inside"].clear()
        self.assertIn("open already", self.ask("reef/1", editors=["editor 7", "moon-2", "cove-2"])[1])

    def test_order_and_silence(self):
        self.ask("a/1", editors=["x", "y", "z"])
        self.now += 5
        self.ask("b/1", editors=["x", "y", "z"])
        self.assertIn("first go a/1", self.ask("b/1", editors=["x", "y"])[1])
        self.now += turn.SILENT+1
        self.assertTrue(self.ask("b/1", editors=["x", "y"])[0])
        self.assertEqual(self.state["order"], ["a/1"])

    def test_user_games_and_memory(self):
        self.assertIn("playing Chess", self.ask("a/1", game="Chess")[1])
        self.now += turn.REST-1
        self.assertIn("just closed", self.ask("a/1")[1])
        self.now += 2
        self.assertIn("memory", self.ask("a/1", free=7)[1])
        self.assertTrue(self.ask("a/1", own="Park")[0])
        self.assertFalse(self.ask("b/1", own="Park")[0])
        self.assertIn("memory", self.ask("b/1", free=11)[1])        # the first one is still growing

    def test_abandoned_turns(self):
        self.ask("a/1")
        self.now += turn.IDLE+1
        self.assertFalse(turn.sweep(self.state, {"editors": ["a-2"]}, self.now))
        self.now += turn.IDLE+1
        self.assertEqual(turn.sweep(self.state, self.seen, self.now)[0][0], "a/1")

    def test_who_is_the_user(self):
        """By name even when Windows hides the program: listed games, and players made here."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for path in ("_worktrees/.turns", "park-data/Builds/latest"):
                (root/path).mkdir(parents=True)
            (root/"_worktrees/.turns/games.txt").write_text("Chess.exe\n")
            (root/"park-data/Builds/latest/Park.exe").touch()
            with patch.object(turn, "look", lambda pid: ("", "")):
                for name, game, own in (("chess.exe", "chess.exe", ""), ("park.exe", "", "park"), ("other.exe", "", "")):
                    with patch.object(turn, "processes", lambda: [(1, name)]):
                        seen = turn.machine(root)
                    self.assertEqual((seen["game"], seen["own"]), (game, own))

    def test_which_clone_has_an_editor(self):
        """With or without quotes around the project."""
        with tempfile.TemporaryDirectory() as temp:
            for line in (r'Unity.exe -projectPath C:\w\_worktrees\park-2 -logFile C:\w\a.log', r'"Unity.exe" -projectPath "C:/w/_worktrees/Park-2" -quit'):
                with patch.object(turn, "processes", lambda: [(1, "unity.exe")]), patch.object(turn, "look", lambda pid: ("x", line)):
                    self.assertEqual(turn.machine(Path(temp))["editors"], ["park-2"])

    def test_the_real_machine(self):
        seen = turn.machine(Path(__file__).resolve().parents[1])
        self.assertGreater(seen["free"], 0)
        self.assertIn("python", turn.look(os.getpid())[0].lower())


if __name__ == "__main__":
    unittest.main()
