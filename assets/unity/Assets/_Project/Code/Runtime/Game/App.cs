using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using __NAME__.Audio;
using __NAME__.Text;
using __NAME__.UI;

namespace __NAME__.Game
{
    /// <summary>
    /// Lives from start to end: the options, the main menu over the first scene and the pause over the others. Nothing has
    /// to be placed in a scene.
    /// </summary>
    public sealed class App : MonoBehaviour
    {
        private Menu _menu;
        private Preferences _preferences;
        private int _closed;
        private static bool Playing => SceneManager.GetActiveScene().buildIndex > 0;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Begin() => DontDestroyOnLoad(new GameObject("App", typeof(App)));

        private void Awake()
        {
            _menu = Menu.Create(transform);
            _menu.Chosen = Sound.Tick;
            _preferences = new Preferences(_menu);
            SceneManager.sceneLoaded += Loaded;
            InputSystem.onDeviceChange += Device;
            if (Launch.Playtest != null) gameObject.AddComponent<Playtest>();
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= Loaded;
            InputSystem.onDeviceChange -= Device;
        }

        private void OnApplicationQuit() => _preferences.Save();

        private void Update()
        {
            _preferences.Tick();
            bool start = Gamepad.current != null && Gamepad.current.startButton.wasPressedThisFrame;
            bool escape = Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame;
            // The key that closes the pause does not open it again.
            if (!Playing || Time.frameCount == _closed) return;
            if (!_menu.IsOpen && (start || escape)) Pause(0);
            else if (_menu.IsOpen && start) Resume();
        }

        private void Loaded(Scene scene, LoadSceneMode mode)
        {
            if (mode == LoadSceneMode.Additive) return;
            Time.timeScale = 1;
            if (Playing) Resume();
            else Title(0);
        }

        // Unplugging the controller stops the game.
        private void Device(InputDevice device, InputDeviceChange change)
        {
            if (device is Gamepad && change == InputDeviceChange.Disconnected && Playing && !_menu.IsOpen) Pause(0);
        }

        private void Title(int selected)
        {
            string version = Launch.Version();
            _menu.Open(Say.Own(Application.productName), true, new[]
            {
                new MenuItem(new Say("Jugar", "Play"), () => SceneManager.LoadScene(1)),
                new MenuItem(new Say("Opciones", "Options"), () => OpenOptions(true)),
                new MenuItem(new Say("Salir del juego", "Quit game"), Application.Quit)
            }, null, selected, version == "" ? "" : Say.It("Versión {0}", "Version {0}", version));
        }

        private void Pause(int selected)
        {
            Time.timeScale = 0;
            _menu.Open(new Say("Pausa", "Paused"), false, new[]
            {
                new MenuItem(new Say("Continuar", "Continue"), Resume),
                new MenuItem(new Say("Opciones", "Options"), () => OpenOptions(false)),
                new MenuItem(new Say("Menú principal", "Main menu"), () => SceneManager.LoadScene(0))
            }, Resume, selected);
        }

        private void Resume()
        {
            _preferences.Save();
            Time.timeScale = 1;
            _closed = Time.frameCount;
            _menu.Close();
        }

        private void OpenOptions(bool title)
        {
            void Back()
            {
                _preferences.Save();
                if (title) Title(1);
                else Pause(1);
            }

            _menu.Open(new Say("Opciones", "Options"), title,
                OptionsPage.Rows(_preferences.Options, _preferences.Machine, _preferences.Changed, Back), Back);
        }
    }
}
