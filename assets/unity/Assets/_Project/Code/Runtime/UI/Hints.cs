using UnityEngine;
using UnityEngine.UI;
using __NAME__.Interaction;
using __NAME__.Text;
using Label = UnityEngine.UI.Text;

namespace __NAME__.UI
{
    /// <summary>
    /// What each button does here, at the bottom left, with the drawings of the last device touched. Only what does something:
    /// hints.Show((Controls.Of(Act.Use), new Say("Abrir", "Open"))).
    /// </summary>
    public sealed class Hints : MonoBehaviour
    {
        private const float Letters = 19;
        private (Press press, Say text)[] _shown = { };
        private Glyph[] _glyphs = { };
        private Label[] _texts = { };
        private Canvas _canvas;
        private float _scale;

        /// <summary>In per cent.</summary>
        public int TextSize = 100;

        public static Hints Create(Transform parent) => Menu.Screen("Hints", parent, 101).gameObject.AddComponent<Hints>();

        private void Awake()
        {
            _canvas = GetComponent<Canvas>();
            Controls.Changed += Refresh;
        }

        private void OnDestroy() => Controls.Changed -= Refresh;

        private void LateUpdate()
        {
            if (_scale != _canvas.scaleFactor) Refresh();
        }

        public void Show(params (Press press, Say text)[] hints)
        {
            foreach (Transform old in transform)
            {
                old.gameObject.SetActive(false);
                Destroy(old.gameObject);
            }

            _shown = hints;
            _glyphs = new Glyph[hints.Length];
            _texts = new Label[hints.Length];
            for (int i = 0; i < hints.Length; i++)
            {
                _glyphs[i] = Glyph.Create(transform);
                _glyphs[i].Rect.anchorMin = _glyphs[i].Rect.anchorMax = _glyphs[i].Rect.pivot = Vector2.zero;
                _texts[i] = Menu.Write("Text", transform, TextAnchor.MiddleLeft);
                _texts[i].rectTransform.anchorMax = _texts[i].rectTransform.pivot = Vector2.zero;
                _texts[i].gameObject.AddComponent<Shadow>().effectDistance = new Vector2(1, -1);
            }

            Refresh();
        }

        public void Refresh()
        {
            _scale = _canvas.scaleFactor;
            float across = 24, size = Letters * TextSize / 100, high = Mathf.Round(size * 1.4f);
            for (int i = 0; i < _shown.Length; i++)
            {
                _glyphs[i].Rect.anchoredPosition = new Vector2(across, 12);
                across += _glyphs[i].Show(Controls.Last, _shown[i].press.On(Controls.Last), high, _scale) + 8;
                _texts[i].text = _shown[i].text;
                _texts[i].fontSize = Mathf.RoundToInt(size);
                _texts[i].rectTransform.anchoredPosition = new Vector2(across, 12);
                _texts[i].rectTransform.sizeDelta = new Vector2(_texts[i].preferredWidth, high);
                across += _texts[i].preferredWidth + 24;
            }
        }
    }
}
