using System;
using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;
using __NAME__.Core;

namespace __NAME__.Game
{
    /// <summary>
    /// The final test of a delivery: "-playtest new" or "-playtest continue", always with "-saves folder". Starts or
    /// continues, plays a moment, saves, checks that the save went on and closes with 0, or with 1 if anything goes wrong.
    /// </summary>
    public sealed class Playtest : MonoBehaviour
    {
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
            var app = GetComponent<App>();
            yield return new WaitForSecondsRealtime(1);
            var data = new SaveData();
            if (Launch.Playtest != "new" && app.Saved(out data) != SaveState.Good) { End(1, "nothing to continue"); yield break; }
            float before = data.seconds;
            app.Play(data);
            yield return new WaitForSecondsRealtime(3);
            if (SceneManager.GetActiveScene().buildIndex != 1) { End(1, "the game did not start"); yield break; }
            if (!app.Save() || app.Saved(out data) != SaveState.Good || data.seconds <= before) { End(1, "not saved"); yield break; }
            End(0, $"done, from {before:0.0} s to {data.seconds:0.0} s");
        }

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
