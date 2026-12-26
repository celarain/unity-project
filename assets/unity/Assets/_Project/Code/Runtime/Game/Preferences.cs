using System;
using System.IO;
using UnityEngine;
using __NAME__.Audio;
using __NAME__.Core;
using __NAME__.Interaction;
using __NAME__.Text;
using __NAME__.UI;

namespace __NAME__.Game
{
    /// <summary>Loads the options, applies them and keeps them in a file of their own.</summary>
    public sealed class Preferences
    {
        public readonly Options Options = new Options();
        public readonly Machine Machine = new Machine
        {
            Deck = SteamDeck.Here, Width = Display.main.systemWidth, Height = Display.main.systemHeight, Hertz = Hertz()
        };

        private readonly string _path = Path.Combine(Launch.Folder, "options.txt");
        private readonly Menu _menu;
        // Changing the window blinks, so it waits until the player has stopped choosing.
        private float _window = float.MaxValue, _look;
        private bool _full, _changed;

        public Preferences(Menu menu)
        {
            _menu = menu;
            bool spanish = Application.systemLanguage == SystemLanguage.Spanish ||
                Application.systemLanguage == SystemLanguage.Catalan || Application.systemLanguage == SystemLanguage.Basque;
            Options.Suggest(Options.Language, (int)(spanish ? Language.Spanish : Language.English));
            int memory = SystemInfo.graphicsMemorySize;
            Options.Suggest(Options.Quality, Machine.Deck || (memory > 0 && memory < 3000) ? 0 : 1);
            if (Machine.Deck) Options.Suggest(Options.TextSize, 115);
            try { Options.Load(_path); }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { Debug.LogWarning("Options not read: " + e.Message); }

            Options.Now = Options;
            Controls.Load(Options, Machine.Deck);
            Say.Now = (Language)Options[Options.Language];
            _menu.TextSize = Options[Options.TextSize];
            Quality();
            Volumes();
            if (!Machine.Deck && !Launch.OwnWindow) Window();
            _look = Time.unscaledTime + 1;
        }

        /// <summary>Applies one that has just changed. The rest are read where they are used.</summary>
        public void Changed(string option)
        {
            _changed = true;
            if (option == Options.FullScreen || option == Options.Width) _window = Time.unscaledTime + .7f;
            else if (option == Options.Quality) Quality();
            else if (option == Options.TextSize) _menu.TextSize = Options[option];
            else if (option == Options.Language) Say.Now = (Language)Options[option];
            else if (option == Options.Volume || option == Options.Music || option == Options.Effects) Volumes();
        }

        /// <summary>Every frame.</summary>
        public void Tick()
        {
            int rate = FrameRate.Chosen(Options[Options.Frames], Machine.Deck, Machine.Hertz);
            int target = Launch.Fps > 0 ? Launch.Fps
                : FrameRate.Target(FrameRate.Now(rate, Machine.Deck, _menu.IsOpen, Application.isFocused));
            if (Application.targetFrameRate != target) Application.targetFrameRate = target;

            if (Time.unscaledTime >= _window) Window();
            if (Time.unscaledTime < _look || _window < float.MaxValue) return;
            // The window may have gone to another monitor, or changed with Alt+Enter.
            _look = Time.unscaledTime + 1;
            Machine.Hertz = Hertz();
            if (Screen.fullScreen == _full) return;
            _full = Screen.fullScreen;
            Options[Options.FullScreen] = _full ? 1 : 0;
            Options.Forget(Options.Width);
            Options.Forget(Options.Height);
            _changed = true;
            Save();
            _menu.Refresh();
        }

        /// <summary>On leaving the options and on closing the game.</summary>
        public void Save()
        {
            if (!_changed) return;
            try
            {
                Options.Save(_path);
                _changed = false;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { Debug.LogWarning("Options not saved: " + e.Message); }
        }

        private void Window()
        {
            _window = float.MaxValue;
            _look = Time.unscaledTime + 1;
            _full = Options[Options.FullScreen] == 1;
            var sizes = ScreenSizes.For(Machine.Width, Machine.Height, _full);
            var (width, height) = sizes[ScreenSizes.Find(sizes, Options[Options.Width], Options[Options.Height])];
            Screen.SetResolution(width, height, _full ? FullScreenMode.FullScreenWindow : FullScreenMode.Windowed);
        }

        // By name: a build leaves out the levels of other platforms.
        private void Quality()
        {
            int level = Array.IndexOf(QualitySettings.names, Options[Options.Quality] == 1 ? "High" : "Low");
            if (level >= 0 && level != QualitySettings.GetQualityLevel()) QualitySettings.SetQualityLevel(level, true);
        }

        private void Volumes() => Sound.Levels(Launch.Mute ? 0 : Options[Options.Volume], Options[Options.Music], Options[Options.Effects]);

        private static int Hertz()
        {
            double rate = Screen.mainWindowDisplayInfo.refreshRate.value;
            return FrameRate.Whole(rate > 0 ? rate : Screen.currentResolution.refreshRateRatio.value);
        }
    }
}
