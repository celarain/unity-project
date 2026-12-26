using System;

namespace __NAME__.Core
{
    /// <summary>
    /// The game in progress, and all that a save holds. To save something more, add a public field: numbers, texts, lists and
    /// other [Serializable] classes work, dictionaries do not. A new field needs nothing else, and an older save opens with
    /// the value written here.
    /// Only when a field changes its meaning, its name or its type: give the new one another name, move the old one to
    /// Retired, raise Current and add its step at the end of Convert.
    /// </summary>
    [Serializable]
    public sealed class SaveData
    {
        public const int Current = 2;

        /// <summary>The game in progress. Read and written from anywhere.</summary>
        public static SaveData Now = new SaveData();

        public int format;
        /// <summary>Played so far. The example of a field that changed: format 1 counted whole minutes.</summary>
        public float seconds;

        public void Convert(Retired old)
        {
            if (format < 2) seconds = old.minutes * 60;
            format = Current;
        }
    }

    /// <summary>Fields that only older saves have.</summary>
    [Serializable]
    public sealed class Retired
    {
        public int minutes;
    }
}
