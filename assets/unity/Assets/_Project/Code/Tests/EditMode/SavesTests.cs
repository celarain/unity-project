using System.IO;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using __NAME__.Core;
using __NAME__.Game;

namespace __NAME__.Tests
{
    public class SavesTests
    {
        private string _folder, _file;
        private Saves _saves;

        [SetUp]
        public void Begin()
        {
            _folder = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName());
            Directory.CreateDirectory(_folder);
            _file = Path.Combine(_folder, "save.json");
            _saves = new Saves(_folder);
        }

        [TearDown] public void End() => Directory.Delete(_folder, true);

        private (SaveState, float) Opened() => (_saves.Read(out SaveData data), data?.seconds ?? -1);

        [Test]
        public void ItComesBackAsItWas()
        {
            Assert.AreEqual((SaveState.None, -1f), Opened());
            Assert.IsTrue(_saves.Write(new SaveData { seconds = 12.5f }));
            Assert.AreEqual((SaveState.Good, 12.5f), Opened());
        }

        [TestCase(""), TestCase("{\"format\":2,\"seco"), TestCase("\0\0\0\0"), TestCase("{}"), TestCase(null)]
        public void ABrokenOneOpensThePreviousAndNeverReplacesIt(string broken)
        {
            LogAssert.ignoreFailingMessages = true;
            _saves.Write(new SaveData { seconds = 1 });
            _saves.Write(new SaveData { seconds = 2 });
            if (broken == null) File.Delete(_file);
            else File.WriteAllText(_file, broken);
            Assert.AreEqual((SaveState.Good, 1f), Opened());
            Assert.IsTrue(_saves.Write(new SaveData { seconds = 3 }));
            Assert.AreEqual((SaveState.Good, 3f), Opened());
            File.WriteAllText(_file, "rubbish");
            Assert.AreEqual((SaveState.Good, 1f), Opened());
            File.WriteAllText(_file + ".old", "rubbish");
            Assert.AreEqual((SaveState.Broken, -1f), Opened());
        }

        /// <summary>One like this for each old format, exactly as that version wrote it.</summary>
        [Test]
        public void AnOlderFormatOpens()
        {
            File.WriteAllText(_file, "{\"format\":1,\"minutes\":12}");
            Assert.AreEqual((SaveState.Good, 720f), Opened());
        }

        [Test]
        public void ANewerOneIsLeftAlone()
        {
            _saves.Write(new SaveData());
            _saves.Write(new SaveData());
            string newer = "{\"format\":" + (SaveData.Current + 1) + ",\"seconds\":9}";
            File.WriteAllText(_file, newer);
            Assert.AreEqual((SaveState.Newer, -1f), Opened());
            Assert.IsFalse(_saves.Write(new SaveData()));
            Assert.AreEqual(newer, File.ReadAllText(_file));
        }
    }
}
