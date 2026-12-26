using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using __NAME__.Core;
using __NAME__.Game;
using __NAME__.Text;

namespace __NAME__.Tests
{
    public class BaseTests
    {
        [Test]
        public void TheProjectHasNoSplashAndNoVerticalSync()
        {
            Assert.IsFalse(PlayerSettings.SplashScreen.show);
            StringAssert.DoesNotMatch("vSyncCount: [1-9]", File.ReadAllText("ProjectSettings/QualitySettings.asset"));
            CollectionAssert.IsSubsetOf(new[] { "Low", "High" }, QualitySettings.names);
        }

        [Test]
        public void TheFrameRateFollowsTheMonitorUntilThePlayerChooses()
        {
            Assert.AreEqual((165, 144, 60), (FrameRate.Whole(164.06), FrameRate.Whole(143.9), FrameRate.Whole(59.94)));
            Assert.AreEqual((165, 144, 60, 60), (FrameRate.Default(false, 240), FrameRate.Default(false, 144),
                FrameRate.Default(false, 0), FrameRate.Default(true, 90)));
            CollectionAssert.AreEqual(new[] { 45, 60, 75, FrameRate.Unlimited }, FrameRate.Rates(false, 75));
            Assert.AreEqual(60, FrameRate.Chosen(120, false, 60), "a rate the new monitor does not reach");
            int saved = FrameRate.Next(FrameRate.Auto, 1, false, 144);
            Assert.AreEqual(FrameRate.Unlimited, saved);
            Assert.AreEqual(FrameRate.Auto, FrameRate.Next(saved, -1, false, 144));
            Assert.AreEqual((-1, 60, 30, 10), (FrameRate.Target(FrameRate.Now(FrameRate.Unlimited, false, false, true)),
                FrameRate.Now(FrameRate.Unlimited, false, true, true), FrameRate.Now(60, true, true, true),
                FrameRate.Now(144, false, false, false)));
        }

        [Test]
        public void OnlyWhatWasChosenIsKept()
        {
            string folder = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName()), path = Path.Combine(folder, "options.txt");
            try
            {
                var options = new Options { [Options.Shake] = 40 };
                options.Save(path);
                options[Options.Music] = 0;
                options.Save(path);
                Assert.AreEqual("music=0\nshake=40\n", File.ReadAllText(path));
                var again = new Options();
                again.Suggest(Options.TextSize, 115);
                again.Load(path);
                Assert.AreEqual((0, 40, 115), (again[Options.Music], again[Options.Shake], again[Options.TextSize]));
            }
            finally { Directory.Delete(folder, true); }

            var broken = new Options();
            broken.Read("text_size=9999\nshake=\nrubbish");
            Assert.AreEqual((100, 100), (broken[Options.TextSize], broken[Options.Shake]));
        }

        [Test]
        public void SizesFitTheMonitor()
        {
            CollectionAssert.AreEqual(new[] { (3440, 1440), (2580, 1080), (1720, 720) }, ScreenSizes.For(3440, 1440, true));
            Assert.AreEqual((1600, 900), ScreenSizes.For(1920, 1080, false)[0]);
            Assert.IsNotEmpty(ScreenSizes.For(1024, 600, false));
        }

        [Test]
        public void TheDeckAndTheVersionAreRecognized()
        {
            Assert.IsTrue(SteamDeck.Is(null, "Valve Jupiter", "", 0, 0));
            Assert.IsTrue(SteamDeck.Is("1", null, null, 0, 0));
            Assert.IsFalse(SteamDeck.Is(null, "Desktop", "AMD Radeon RX 6800", 0x1002, 0x73BF));
            Assert.AreEqual("0.0042", Launch.VersionIn("{ \"number\": \"0007\", \"version\": \"0.0042\" }"));
            Assert.IsNull(Launch.VersionIn("{ \"number\": \"0007\" }"));
        }
    }

    public class SayTests
    {
        private Language _before;
        [SetUp] public void Keep() => _before = Say.Now;
        [TearDown] public void Restore() => Say.Now = _before;

        [Test]
        public void ATextFollowsTheLanguage()
        {
            Say.Now = Language.Spanish;
            Assert.AreEqual(("1 vida", "1.200 vidas", "2,5", "12 %", "lista"), Sample());
            Say.Now = Language.English;
            Assert.AreEqual(("1 life", "1,200 lives", "2.5", "12%", "ready"), Sample());
        }

        private static (string, string, string, string, string) Sample() => (Lives(1), Lives(1200), Say.Decimal(2.5), Say.Percent(12),
            Say.She(true, "listo", "lista", "ready"));

        private static string Lives(int n) => Say.Many(n, "{0} vida", "{0} vidas", "{0} life", "{0} lives");

        private const string Quoted = "\"((?:[^\"\\\\]|\\\\.)*)\"";
        private static readonly Regex Pair = new Regex(@"(?:Say\.It|new Say)\(\s*" + Quoted + @"\s*,\s*" + Quoted);
        private static readonly Regex Four = new Regex(@"Say\.Many\([^""]*" + Quoted + @"\s*,\s*" + Quoted + @"\s*,\s*" + Quoted + @"\s*,\s*" + Quoted);
        private static readonly Regex Loose = new Regex(@"\.text\s*=\s*\$?""[^""]*\p{L}");

        /// <summary>Reads the code. What is the same in both languages on purpose goes with Say.Own.</summary>
        [Test]
        public void EveryTextIsInBothLanguages()
        {
            var wrong = Directory.GetFiles("Assets/_Project/Code/Runtime", "*.cs", SearchOption.AllDirectories).SelectMany(file =>
            {
                string code = Regex.Replace(File.ReadAllText(file), @"(?m)^\s*//.*$", "");
                return Pair.Matches(code).Cast<Match>().Where(m => Bad(m.Groups[1].Value, m.Groups[2].Value))
                    .Concat(Four.Matches(code).Cast<Match>().Where(m => Bad(m.Groups[1].Value, m.Groups[3].Value) || Bad(m.Groups[2].Value, m.Groups[4].Value)))
                    .Concat(Loose.Matches(code).Cast<Match>())
                    .Select(m => Path.GetFileName(file) + "  " + m.Value);
            }).ToArray();
            Assert.IsEmpty(wrong, string.Join("\n", wrong));
        }

        [TestCase("Hola", "Hello", false), TestCase("Hola", "", true), TestCase("Hola", "Hola", true), TestCase("{0} oro", "gold", true)]
        public void AMissingOneIsNoticed(string es, string en, bool bad) => Assert.AreEqual(bad, Bad(es, en));

        private static bool Bad(string es, string en) => string.IsNullOrWhiteSpace(es) || string.IsNullOrWhiteSpace(en) || es == en ||
            !Gaps(es).SequenceEqual(Gaps(en));

        private static string[] Gaps(string text) => Regex.Matches(text, @"\{\d+").Cast<Match>().Select(m => m.Value).Distinct().OrderBy(g => g).ToArray();
    }
}
