using UnityEngine;
using UnityEngine.UI;
using __NAME__.Interaction;
using Label = UnityEngine.UI.Text;

namespace __NAME__.UI
{
    /// <summary>A key or a button drawn on the screen, as high as it is told and as wide as what is written on it.</summary>
    public sealed class Glyph : MonoBehaviour
    {
        private Image _image;
        private Label _label;
        public RectTransform Rect => _image.rectTransform;

        public static Glyph Create(Transform parent)
        {
            Image image = Menu.Box("Glyph", parent, Vector2.one / 2, Vector2.one / 2, Menu.Ink);
            image.raycastTarget = false;
            var glyph = image.gameObject.AddComponent<Glyph>();
            glyph._image = image;
            glyph._label = Menu.Write("Label", image.transform, TextAnchor.MiddleCenter);
            glyph._label.color = Menu.Dark;
            glyph._label.fontStyle = FontStyle.Bold;
            return glyph;
        }

        /// <param name="scale">Of the canvas, to draw it in real pixels.</param>
        /// <returns>How wide it is.</returns>
        public float Show(Device device, int code, float height, float scale, bool faint = false)
        {
            var (shape, label) = GlyphArt.Of(device, code);
            _label.text = label;
            _label.fontSize = Mathf.RoundToInt(height * (shape == Shape.Stick && label.Length > 1 ? .42f : .6f));
            int high = Mathf.Max(8, Mathf.RoundToInt(height * scale)), wide = high;
            if (shape == Shape.Cap) wide = Mathf.Max(high, Mathf.CeilToInt((_label.preferredWidth + height * .5f) * scale));
            _image.sprite = GlyphArt.Draw(shape, wide, high);
            _image.color = new Color(Menu.Ink.r, Menu.Ink.g, Menu.Ink.b, faint ? .45f : 1);
            Rect.sizeDelta = new Vector2(wide, high) / scale;
            return wide / scale;
        }
    }
}
