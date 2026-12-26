using System;
using System.Collections.Generic;
using __NAME__.Core;
using __NAME__.Text;

namespace __NAME__.UI
{
    /// <summary>What the options page needs to know of the machine.</summary>
    public sealed class Machine
    {
        public bool Deck;
        public int Width, Height, Hertz;
    }

    /// <summary>The rows of the options. Each change is told by its name and applied at once.</summary>
    public static class OptionsPage
    {
        public static List<MenuItem> Rows(Options options, Machine machine, Action<string> changed, Action controls, Action back)
        {
            var rows = new List<MenuItem>();

            void Row(Say name, Func<string> value, Action<int> step, string option) =>
                rows.Add(new MenuItem(name, value, by => { step(by); changed(option); }));

            void Switch(Say name, string option, Func<string> value) =>
                Row(name, value, _ => options[option] = 1 - options[option], option);

            void Level(Say name, string option) =>
                Row(name, () => Say.Percent(options[option]), by => options[option] = Math.Max(0, Math.Min(100, options[option] + by * 10)), option);

            List<(int width, int height)> Sizes() => ScreenSizes.For(machine.Width, machine.Height, options[Options.FullScreen] == 1);
            int Size() => ScreenSizes.Find(Sizes(), options[Options.Width], options[Options.Height]);
            string OnOff(string option) => options[option] == 1 ? new Say("Sí", "On") : new Say("No", "Off");

            rows.Add(new MenuItem(new Say("Controles", "Controls"), controls));
            // The Deck is always in full screen, at its own size.
            if (!machine.Deck)
            {
                Row(new Say("Pantalla", "Display"),
                    () => options[Options.FullScreen] == 1 ? new Say("Completa", "Full screen") : new Say("Ventana", "Window"),
                    _ =>
                    {
                        options[Options.FullScreen] = 1 - options[Options.FullScreen];
                        options.Forget(Options.Width);
                        options.Forget(Options.Height);
                    }, Options.FullScreen);
                Row(new Say("Tamaño", "Size"),
                    () => Sizes()[Size()].width + " × " + Sizes()[Size()].height,
                    by => (options[Options.Width], options[Options.Height]) = Sizes()[(Size() + by + Sizes().Count) % Sizes().Count],
                    Options.Width);
            }

            Switch(new Say("Calidad", "Quality"), Options.Quality,
                () => options[Options.Quality] == 1 ? new Say("Alta", "High") : new Say("Baja", "Low"));
            Row(new Say("Límite de fps", "Frame rate limit"),
                () =>
                {
                    int rate = FrameRate.Chosen(options[Options.Frames], machine.Deck, machine.Hertz);
                    return rate == FrameRate.Unlimited ? new Say("Sin límite", "No limit").ToString() : rate.ToString();
                },
                by => options[Options.Frames] = FrameRate.Next(options[Options.Frames], by, machine.Deck, machine.Hertz), Options.Frames);
            Row(new Say("Tamaño de letra", "Text size"), () => Say.Percent(options[Options.TextSize]),
                by => options[Options.TextSize] = 100 + ((options[Options.TextSize] - 100) / 15 + by + 3) % 3 * 15, Options.TextSize);
            Level(new Say("Volumen general", "Master volume"), Options.Volume);
            Level(new Say("Música", "Music"), Options.Music);
            Level(new Say("Efectos", "Effects"), Options.Effects);
            Level(new Say("Temblor de cámara", "Camera shake"), Options.Shake);
            Switch(new Say("Destellos", "Flashes"), Options.Flashes, () => OnOff(Options.Flashes));
            Switch(new Say("Idioma", "Language"), Options.Language,
                () => options[Options.Language] == (int)Language.English ? Say.Own("English") : Say.Own("Español"));
            rows.Add(new MenuItem(new Say("Volver", "Back"), back));
            return rows;
        }
    }
}
