using System;
using System.Collections.Generic;

namespace __NAME__.Core
{
    /// <summary>
    /// How many frames a second to draw. The player's choice wins. Until then, the rate of the monitor, 165 at most, and 60
    /// on a Steam Deck. Rules and simulation never depend on this.
    /// </summary>
    public static class FrameRate
    {
        public const int Auto = -1, Unlimited = 0, Deck = 60, Most = 165, Menu = 60, DeckMenu = 30, Away = 10;
        private static readonly int[] DeckRates = { 45, 60, 90 }, DeskRates = { 45, 60, 90, 120, 144, 165 },
            Screens = { 60, 75, 90, 100, 120, 144, 165 };

        /// <summary>Windows gives a 165 monitor as 164, and others as 59, 119 or 143.</summary>
        public static int Whole(double hertz)
        {
            int whole = hertz > 0 && hertz < 1000 ? (int)Math.Round(hertz) : 0;
            foreach (int rate in Screens)
            {
                if (Math.Abs(whole - rate) <= 1) return rate;
            }

            return whole;
        }

        public static int Default(bool deck, int hertz) => deck ? Deck : Math.Min(hertz > 0 ? hertz : 60, Most);

        /// <summary>What the options offer. The monitor's own rate is always there.</summary>
        public static List<int> Rates(bool deck, int hertz)
        {
            if (deck) return new List<int>(DeckRates);
            int own = Default(false, hertz);
            var rates = new List<int>(Array.FindAll(DeskRates, r => r < own)) { own, Unlimited };
            return rates;
        }

        /// <summary>The rate in use. Read every frame, so it makes no list. A saved one that is not offered counts as none.</summary>
        public static int Chosen(int saved, bool deck, int hertz)
        {
            int own = Default(deck, hertz);
            bool offered = deck ? Array.IndexOf(DeckRates, saved) >= 0
                : saved == Unlimited || (saved < own && Array.IndexOf(DeskRates, saved) >= 0);
            return offered ? saved : own;
        }

        /// <summary>What to keep after a step. The default is kept as such, so it follows a change of monitor.</summary>
        public static int Next(int saved, int step, bool deck, int hertz)
        {
            List<int> rates = Rates(deck, hertz);
            int next = rates[(rates.IndexOf(Chosen(saved, deck, hertz)) + step + rates.Count) % rates.Count];
            return next == Default(deck, hertz) ? Auto : next;
        }

        /// <summary>Fewer in menus and without focus. "No limit" is for playing, not for a still screen.</summary>
        public static int Now(int rate, bool deck, bool menu, bool focused)
        {
            int cap = !focused ? Away : menu ? deck ? DeckMenu : Menu : Unlimited;
            return cap == Unlimited ? rate : rate == Unlimited ? cap : Math.Min(rate, cap);
        }

        /// <summary>Unity's own value for no limit is -1.</summary>
        public static int Target(int rate) => rate == Unlimited ? -1 : rate;
    }
}
