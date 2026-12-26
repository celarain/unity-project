using System;
using System.IO;
using UnityEngine;

namespace __NAME__.Game
{
    /// <summary>
    /// Whether this is a Steam Deck. Any one of the signs is enough: an old Proton hides the model of the machine, and a
    /// start from the desktop has no SteamDeck variable.
    /// </summary>
    public static class SteamDeck
    {
        private static bool? _here;
        public static bool Here => _here ??= Launch.AsDeck || Read();

        private static bool Read()
        {
            string model = SystemInfo.deviceModel;
            // Under Proton the machine's own files hang from Z:.
            if (!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("STEAM_COMPAT_DATA_PATH")))
            {
                try { model += " " + File.ReadAllText(@"Z:\sys\devices\virtual\dmi\id\product_name"); }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is NotSupportedException) { }
            }

            return Is(Environment.GetEnvironmentVariable("SteamDeck"), model, SystemInfo.graphicsDeviceName,
                SystemInfo.graphicsDeviceVendorID, SystemInfo.graphicsDeviceID);
        }

        public static bool Is(string variable, string model, string graphics, int vendor, int device)
        {
            bool Has(string text, string part) => text != null && text.IndexOf(part, StringComparison.OrdinalIgnoreCase) >= 0;
            return variable == "1" || Has(model, "Jupiter") || Has(model, "Galileo") ||
                // The chip of the LCD and OLED models. No PC carries it.
                Has(graphics, "VANGOGH") || Has(graphics, "Custom GPU 0405") || Has(graphics, "Custom GPU 0932") ||
                (vendor == 0x1002 && (device == 0x163F || device == 0x1435));
        }
    }
}
