using System.Collections.Generic;

namespace __NAME__.Core
{
    /// <summary>The sizes the options offer, the default first.</summary>
    public static class ScreenSizes
    {
        private static readonly (int, int)[] Windows =
            { (3440, 1440), (2560, 1440), (1920, 1080), (1600, 900), (1280, 800), (1280, 720) };

        /// <summary>In full screen always in the shape of the monitor, so there are no black bars. A window, smaller than it.</summary>
        public static List<(int width, int height)> For(int width, int height, bool fullScreen)
        {
            var sizes = new List<(int, int)>();
            if (fullScreen)
            {
                foreach (int part in new[] { 100, 75, 50 })
                {
                    if (part == 100 || height * part / 100 >= 720) sizes.Add((width * part / 100, height * part / 100));
                }

                return sizes;
            }

            foreach (var (w, h) in Windows)
            {
                if (w < width && h < height) sizes.Add((w, h));
            }

            if (sizes.Count == 0) sizes.Add((width * 3 / 4, height * 3 / 4));
            return sizes;
        }

        /// <summary>Where the chosen size is in that list, or the default.</summary>
        public static int Find(List<(int width, int height)> sizes, int width, int height)
        {
            int at = sizes.IndexOf((width, height));
            return at < 0 ? 0 : at;
        }
    }
}
