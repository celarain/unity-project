using System;
using System.IO;
using System.Text.RegularExpressions;
using UnityEngine;

namespace __NAME__.Game
{
    /// <summary>
    /// What the game was opened with. "-fps N" caps our own test runs and wins over the option, "-saves folder" keeps them
    /// away from the player's files, "-mute" silences it, "-deck" plays as on a Steam Deck, and "-playtest" is in Playtest.
    /// </summary>
    public static class Launch
    {
        private static readonly string[] Args = Environment.GetCommandLineArgs();

        public static readonly int Fps = int.TryParse(After("-fps"), out int fps) && fps >= 10 && fps <= 1000 ? fps : 0;
        public static readonly bool AsDeck = Array.IndexOf(Args, "-deck") >= 0;
        public static readonly bool Mute = Array.IndexOf(Args, "-mute") >= 0;
        public static readonly string Playtest = After("-playtest");
        public static readonly bool OwnFolder = After("-saves") != null;
        /// <summary>Unity's own arguments for the window win over the options.</summary>
        public static readonly bool OwnWindow = Array.Exists(Args, a => a.StartsWith("-screen-"));

        /// <summary>Where the options and the saves go. The editor has a folder of its own, outside Git.</summary>
        public static readonly string Folder = After("-saves") ?? (Application.isEditor
            ? Path.GetFullPath(Path.Combine(Application.dataPath, "../UserSettings/Player")) : Application.persistentDataPath);

        private static string After(string name)
        {
            int at = Array.IndexOf(Args, name);
            return at >= 0 && at + 1 < Args.Length ? Args[at + 1] : null;
        }

        /// <summary>The number of this build, "0.0042", from the BUILD.json beside the executable or from the project.</summary>
        public static string Version()
        {
            string text = "";
            try { text = File.ReadAllText(Path.Combine(Application.dataPath, "../BUILD.json")); }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }
            return VersionIn(text) ?? VersionIn("\"version\": \"" + Application.version + "\"") ?? "";
        }

        public static string VersionIn(string build)
        {
            Match found = Regex.Match(build, "\"version\"\\s*:\\s*\"(\\d+\\.\\d{4})\"");
            return found.Success ? found.Groups[1].Value : null;
        }
    }
}
