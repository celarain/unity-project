using System;
using System.Globalization;

namespace __NAME__.Text
{
    public enum Language { Spanish, English }

    /// <summary>
    /// Everything the game says, in both languages side by side, so neither is ever missing. Whole sentences with their gaps,
    /// never put together from bits. SayTests reads the code and complains about an empty, repeated or mismatched one.
    /// <code>
    /// new Say("Jugar", "Play")
    /// Say.It("Faltan {0} puntos", "{0} points to go", points)
    /// Say.Many(n, "{0} vida", "{0} vidas", "{0} life", "{0} lives")
    /// Say.She(she, "listo", "lista", "ready")
    /// </code>
    /// A Say changes with the language. A string kept from before does not.
    /// </summary>
    public readonly struct Say
    {
        public static Language Now = Language.English;
        public static bool English => Now == Language.English;

        private readonly string _es, _en;

        public Say(string es, string en) { _es = es; _en = en; }

        /// <summary>The same in both, such as a name.</summary>
        public static Say Own(string name) => new Say(name, name);

        public override string ToString() => (English ? _en : _es) ?? "";
        public static implicit operator string(Say say) => say.ToString();

        public static string It(string es, string en, params object[] gaps) =>
            string.Format(CultureInfo.InvariantCulture, English ? en : es, Figures(gaps));

        /// <summary>By how many there are. {0} is the number, and the rest go from {1}.</summary>
        public static string Many(int n, string one, string many, string enOne, string enMany, params object[] more)
        {
            var gaps = new object[more.Length + 1];
            gaps[0] = n;
            Array.Copy(more, 0, gaps, 1, more.Length);
            return n == 1 ? It(one, enOne, gaps) : It(many, enMany, gaps);
        }

        /// <summary>By the gender of what is spoken of. English only tells people apart, when it is given.</summary>
        public static string She(bool she, string he, string her, string en, string enHer = null) =>
            English ? she && enHer != null ? enHer : en : she ? her : he;

        private static readonly NumberFormatInfo Spanish = new NumberFormatInfo
            { NumberGroupSeparator = ".", NumberDecimalSeparator = ",", NumberGroupSizes = new[] { 3 } };

        private static NumberFormatInfo Format => English ? NumberFormatInfo.InvariantInfo : Spanish;

        /// <summary>1.240 in Spanish, 1,240 in English.</summary>
        public static string Number(int n) => n.ToString("#,0", Format);

        /// <summary>2,5 and 2.5.</summary>
        public static string Decimal(double value, string format = "0.0") => value.ToString(format, Format);

        /// <summary>12 % and 12%.</summary>
        public static string Percent(int n) => n + (English ? "%" : " %");

        private static object[] Figures(object[] gaps) =>
            Array.ConvertAll(gaps, gap => gap is int n ? Number(n) : gap is float f ? Decimal(f) : gap is double d ? Decimal(d) : gap);
    }
}
