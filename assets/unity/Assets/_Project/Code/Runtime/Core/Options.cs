using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

namespace __NAME__.Core
{
    /// <summary>
    /// What the player chose, as whole numbers by name. Only what was chosen is kept in the file, so a default that changes
    /// reaches whoever never touched it. A new option is one more line in the table.
    /// </summary>
    public sealed class Options
    {
        public const string FullScreen = "full_screen", Width = "width", Height = "height", Quality = "quality",
            Frames = "frames", TextSize = "text_size", Volume = "volume", Music = "music", Effects = "effects",
            Shake = "shake", Flashes = "flashes", Language = "language", Buttons = "buttons";

        /// <summary>The ones in use. Read from anywhere: Options.Now[Options.Shake].</summary>
        public static Options Now = new Options();

        private readonly Dictionary<string, (int normal, int least, int most)> _table = new Dictionary<string, (int, int, int)>
        {
            { FullScreen, (1, 0, 1) },
            { Width, (0, 0, 16384) },       // 0: the size that suits the monitor
            { Height, (0, 0, 16384) },
            { Quality, (1, 0, 1) },         // the levels of the project, from the lightest
            { Frames, (FrameRate.Auto, FrameRate.Auto, 1000) },
            { TextSize, (100, 100, 130) },
            { Volume, (100, 0, 100) },
            { Music, (100, 0, 100) },
            { Effects, (100, 0, 100) },
            { Shake, (100, 0, 100) },
            { Flashes, (1, 0, 1) },
            { Language, (1, 0, 1) },        // Text.Language
            { Buttons, (0, 0, 4) },         // 0: those of the controller in use
        };

        private readonly SortedDictionary<string, int> _chosen = new SortedDictionary<string, int>(StringComparer.Ordinal);

        public int this[string name]
        {
            get
            {
                var (normal, least, most) = _table[name];
                return _chosen.TryGetValue(name, out int value) && value >= least && value <= most ? value : normal;
            }
            set => _chosen[name] = value;
        }

        /// <summary>One that belongs to another part of the game, such as each of the controls.</summary>
        public void Add(string name, int normal, int least, int most) => _table[name] = (normal, least, most);

        /// <summary>The default for this machine.</summary>
        public void Suggest(string name, int value) => _table[name] = (value, _table[name].least, _table[name].most);

        /// <summary>Back to the default.</summary>
        public void Forget(string name) => _chosen.Remove(name);

        /// <summary>A line for each, "name=number". A line that is not understood counts as none.</summary>
        public void Read(string text)
        {
            foreach (string line in text.Split('\n'))
            {
                int at = line.IndexOf('=');
                if (at > 0 && int.TryParse(line.Substring(at + 1), NumberStyles.Integer, CultureInfo.InvariantCulture, out int value))
                    _chosen[line.Substring(0, at).Trim()] = value;
            }
        }

        public string Write()
        {
            var text = new StringBuilder();
            foreach (var one in _chosen) text.Append(one.Key).Append('=').Append(one.Value.ToString(CultureInfo.InvariantCulture)).Append('\n');
            return text.ToString();
        }

        public void Load(string path)
        {
            if (File.Exists(path)) Read(File.ReadAllText(path));
        }

        public void Save(string path) => SafeFile.Write(path, Write());
    }
}
