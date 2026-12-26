using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using __NAME__.Audio;
using __NAME__.Core;
using __NAME__.Interaction;
using __NAME__.Text;
using __NAME__.UI;

namespace __NAME__.Game
{
    /// <summary>
    /// Lives from start to end: the options, the main menu over the first scene and the pause over the others. Nothing has
    /// to be placed in a scene. It saves SaveData.Now on pausing, on leaving, on losing the focus and every minute.
    /// </summary>
    public sealed class App : MonoBehaviour
    {
        // A Steam Deck goes to sleep without a word to the game. If the battery dies then, this is all that is lost.
        private const float SaveEvery = 60;

        private readonly Saves _saves = new Saves(Launch.Folder);
        private Menu _menu;
        private Preferences _preferences;
        private int _closed;
        private float _saved;
        private static bool Playing => SceneManager.GetActiveScene().buildIndex > 0;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Begin() => DontDestroyOnLoad(new GameObject("App", typeof(App)));

        private void Awake()
        {
            _menu = Menu.Create(transform);
            _menu.Chosen = Sound.Tick;
            _preferences = new Preferences(_menu);
            SceneManager.sceneLoaded += Loaded;
            InputSystem.onDeviceChange += Unplugged;
            if (Launch.Playtest != null) gameObject.AddComponent<Playtest>();
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= Loaded;
            InputSystem.onDeviceChange -= Unplugged;
        }

        private void OnApplicationQuit()
        {
            _preferences.Save();
            Save();
        }

        private void OnApplicationPause(bool paused) { if (paused) Save(); }
        private void OnApplicationFocus(bool focused) { if (!focused) Save(); }

        private void Update()
        {
            Controls.Tick();
            _preferences.Tick();
            Cursor.visible = Controls.Last == Device.Mouse;
            bool start = Gamepad.current != null && Gamepad.current.startButton.wasPressedThisFrame;
            // The press that closes the pause neither opens it again nor does anything in the game.
            Controls.Playing = Playing && !_menu.IsOpen && Time.frameCount != _closed;
            if (Controls.Playing)
            {
                SaveData.Now.seconds += Time.deltaTime;
                if (Controls.PausePressed) Pause(0);
                else if (Time.unscaledTime - _saved > SaveEvery) Save();
            }
            else if (Playing && _menu.IsOpen && !_menu.IsListening && start) Resume();
        }

        /// <summary>From the beginning, or from where the save was.</summary>
        public void Play(SaveData data)
        {
            SaveData.Now = data;
            SceneManager.LoadScene(1);
        }

        public SaveState Saved(out SaveData data) => _saves.Read(out data);

        /// <summary>The game in progress. False when there is one and it could not be saved.</summary>
        public bool Save()
        {
            _saved = Time.unscaledTime;
            return !Playing || _saves.Write(SaveData.Now);
        }

        private void Loaded(Scene scene, LoadSceneMode mode)
        {
            if (mode == LoadSceneMode.Additive) return;
            Time.timeScale = 1;
            if (Playing) Resume();
            else Title(0);
        }

        // Unplugging the controller stops the game.
        private void Unplugged(InputDevice device, InputDeviceChange change)
        {
            if (device is Gamepad && (change == InputDeviceChange.Disconnected || change == InputDeviceChange.Removed) &&
                Playing && !_menu.IsOpen) Pause(0);
        }

        /// <param name="last">Where to start, counted from the end: what is above changes with the save.</param>
        private void Title(int last)
        {
            string version = Launch.Version();
            var items = new List<MenuItem>();
            SaveState state = Saved(out SaveData data);
            if (state == SaveState.Good)
                items.Add(new MenuItem(new Say("Continuar", "Continue"), () => Play(data)));
            if (state != SaveState.Newer)
                items.Add(new MenuItem(new Say("Partida nueva", "New game"), () => { if (state == SaveState.Good) StartOver(); else Play(new SaveData()); }));
            items.Add(new MenuItem(new Say("Opciones", "Options"), () => OpenOptions(true)));
            items.Add(new MenuItem(new Say("Salir del juego", "Quit game"), Application.Quit));
            Say note = state == SaveState.Newer
                ? new Say("La partida guardada es de una versión más nueva. Actualiza el juego para seguirla.",
                    "The saved game is from a newer version. Update the game to continue it.")
                : new Say("La partida guardada está dañada y no se puede abrir.", "The saved game is damaged and cannot be opened.");
            _menu.Open(Say.Own(Application.productName), true, items, null, last == 0 ? 0 : items.Count - last,
                version == "" ? "" : Say.It("Versión {0}", "Version {0}", version),
                state == SaveState.Newer || state == SaveState.Broken ? () => note : null);
        }

        private void StartOver() =>
            _menu.Open(new Say("Partida nueva", "New game"), true, new[]
            {
                new MenuItem(new Say("Volver", "Back"), () => Title(3)),
                new MenuItem(new Say("Empezar de cero", "Start over"), () => Play(new SaveData()))
            }, () => Title(3), note: () => new Say("Sustituirá a la partida guardada.", "It will replace the saved game."));

        private void Pause(int selected)
        {
            Time.timeScale = 0;
            bool saved = Save();
            _menu.Open(new Say("Pausa", "Paused"), false, new[]
            {
                new MenuItem(new Say("Continuar", "Continue"), Resume),
                new MenuItem(new Say("Opciones", "Options"), () => OpenOptions(false)),
                new MenuItem(new Say("Menú principal", "Main menu"), () => { Save(); SceneManager.LoadScene(0); })
            }, Resume, selected, note: saved ? null : () => new Say("No se ha podido guardar la partida.", "The game could not be saved."));
        }

        private void Resume()
        {
            _preferences.Save();
            Time.timeScale = 1;
            _closed = Time.frameCount;
            _menu.Close();
            if (Playing) _menu.Hints.Show((Controls.Pause, new Say("Pausa", "Pause")));
        }

        private void OpenOptions(bool title)
        {
            void Back()
            {
                _preferences.Save();
                if (title) Title(2);
                else Pause(1);
            }

            void OpenControls() => ControlsPage.Open(_menu, title, _preferences.Options, _preferences.Changed, () => OpenOptions(title));

            _menu.Open(new Say("Opciones", "Options"), title,
                OptionsPage.Rows(_preferences.Options, _preferences.Machine, _preferences.Changed, OpenControls, Back), Back);
        }
    }
}
