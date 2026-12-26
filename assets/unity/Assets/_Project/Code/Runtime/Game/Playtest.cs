using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.SceneManagement;
using __NAME__.Core;

namespace __NAME__.Game
{
    /// <summary>
    /// The final test of a delivery: "-playtest new" or "-playtest continue", always with "-saves folder". Starts or
    /// continues, plays a moment, saves and closes with 0, or with 1 if anything goes wrong.
    /// The starter has nothing to save yet, so it keeps a mark of its own. Once the game has saves, change Begin and Save
    /// to use them, or this proves nothing about them.
    /// </summary>
    public sealed class Playtest : MonoBehaviour
    {
        private const string Mark = "playtest 1";
        private static string SavePath => Path.Combine(Launch.Folder, "playtest.txt");
        private bool _done;

        private void Awake()
        {
            // It runs on a desktop nobody looks at, without focus.
            Application.runInBackground = true;
            Application.logMessageReceived += Watch;
        }

        private IEnumerator Start()
        {
            if (!Launch.OwnFolder) { End(1, "needs -saves"); yield break; }
            yield return new WaitForSecondsRealtime(1);
            if (!Begin(Launch.Playtest == "new")) { End(1, "nothing to continue"); yield break; }
            yield return new WaitForSecondsRealtime(3);
            if (SceneManager.GetActiveScene().buildIndex != 1) { End(1, "the game did not start"); yield break; }
            Save();
            End(0, "done");
        }

        private static bool Begin(bool fresh)
        {
            if (!fresh && (!File.Exists(SavePath) || File.ReadAllText(SavePath) != Mark)) return false;
            SceneManager.LoadScene(1);
            return true;
        }

        private static void Save() => SafeFile.Write(SavePath, Mark);

        private void Watch(string message, string stack, LogType type)
        {
            // The engine complains by itself about a desktop without a mouse. Those come with no stack.
            bool error = type == LogType.Error || type == LogType.Assert;
            if (type == LogType.Exception || (error && !string.IsNullOrEmpty(stack))) End(1, message);
        }

        private void End(int code, string why)
        {
            if (_done) return;
            _done = true;
            Debug.Log($"Playtest {Launch.Playtest}: {why}");
            Application.Quit(code);
        }
    }
}
