using System;
using System.IO;
using UnityEngine;
using __NAME__.Core;

namespace __NAME__.Game
{
    public enum SaveState { None, Good, Broken, Newer }

    /// <summary>
    /// The save file, "save.json", with the previous one beside it as "save.json.old". When the good one is broken or
    /// missing, the previous one opens. One from a newer version is neither opened nor replaced.
    /// </summary>
    public sealed class Saves
    {
        private readonly string _path;
        private string Old => _path + ".old";

        public Saves(string folder) => _path = Path.Combine(folder, "save.json");

        /// <summary>The data comes only with Good.</summary>
        public SaveState Read(out SaveData data)
        {
            SaveState state = Open(_path, out data);
            if (state == SaveState.Good || state == SaveState.Newer) return state;
            SaveState old = Open(Old, out data);
            return old == SaveState.None ? state : old;
        }

        /// <summary>False when it could not be saved.</summary>
        public bool Write(SaveData data)
        {
            try
            {
                if (Read(out _) == SaveState.Newer) return false;
                data.format = SaveData.Current;
                // A broken one never takes the place of the good copy.
                SafeFile.Write(_path, JsonUtility.ToJson(data), Open(_path, out _) == SaveState.Broken ? _path + ".broken" : Old);
                return true;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
            {
                Debug.LogWarning("Not saved: " + e.Message);
                return false;
            }
        }

        private static SaveState Open(string path, out SaveData data)
        {
            data = null;
            if (!File.Exists(path)) return SaveState.None;
            try
            {
                string text = File.ReadAllText(path);
                var read = JsonUtility.FromJson<SaveData>(text);
                if (read == null || read.format < 1) return SaveState.Broken;
                if (read.format > SaveData.Current) return SaveState.Newer;
                read.Convert(JsonUtility.FromJson<Retired>(text));
                data = read;
                return SaveState.Good;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is ArgumentException)
            {
                Debug.LogWarning("Save not read: " + e.Message);
                return SaveState.Broken;
            }
        }
    }
}
