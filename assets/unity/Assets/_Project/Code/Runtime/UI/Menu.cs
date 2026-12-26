using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;
using __NAME__.Text;
using Label = UnityEngine.UI.Text;

namespace __NAME__.UI
{
    /// <summary>
    /// The one screen all the menus use: a title and a column of rows. Plain on purpose. Each game gives it its own look
    /// here, and the pages do not change.
    /// </summary>
    public sealed class Menu : MonoBehaviour
    {
        // Designed at 1280 x 800, the smallest one. It grows with the screen and stays in the centre.
        private const int Wide = 760, RowHeight = 50, TitleHeight = 110, Letters = 24;
        private static readonly Color Ink = new Color(.93f, .94f, .95f), Dark = new Color(.07f, .08f, .1f),
            Lit = new Color(.24f, .3f, .38f);

        private readonly List<MenuRow> _rows = new List<MenuRow>();
        private Canvas _canvas;
        private Image _back;
        private RectTransform _column;
        private Label _title, _corner;
        private Font _font;
        private Say _name;

        /// <summary>What the back button does here. Null when there is nowhere to go back to.</summary>
        public Action Back { get; private set; }
        /// <summary>Told when a row is used, for its sound.</summary>
        public Action Chosen;
        /// <summary>In per cent.</summary>
        public int TextSize = 100;
        public bool IsOpen => _canvas.enabled;

        public static Menu Create(Transform parent)
        {
            var holder = new GameObject("Menu", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster), typeof(Menu));
            holder.transform.SetParent(parent, false);
            return holder.GetComponent<Menu>();
        }

        private void Awake()
        {
            _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            _canvas = GetComponent<Canvas>();
            _canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            _canvas.sortingOrder = 100;
            _canvas.enabled = false;
            var scaler = GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1280, 800);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;

            _back = Box("Back", transform, Vector2.zero, Vector2.one, Dark);
            _column = new GameObject("Column", typeof(RectTransform)).GetComponent<RectTransform>();
            _column.SetParent(transform, false);
            _title = Write("Title", _column, TextAnchor.MiddleCenter);
            Place(_title.rectTransform, 0, TitleHeight);
            _title.fontSize = 48;
            _corner = Write("Corner", transform, TextAnchor.LowerRight);
            _corner.rectTransform.offsetMin = _corner.rectTransform.offsetMax = new Vector2(-24, 16);

            var events = new GameObject("Events", typeof(EventSystem), typeof(InputSystemUIInputModule));
            events.transform.SetParent(transform, false);
            var input = events.GetComponent<InputSystemUIInputModule>();
            input.AssignDefaultActions();
            input.deselectOnBackgroundClick = false;
        }

        /// <param name="solid">Hides what is behind. A pause lets it show through.</param>
        /// <param name="selected">The row to start on, so going back returns to where the player was.</param>
        /// <param name="corner">Small, at the bottom right. For the version.</param>
        public void Open(Say title, bool solid, IReadOnlyList<MenuItem> items, Action back, int selected = 0, string corner = "")
        {
            _name = title;
            Back = back;
            _corner.text = corner;
            _back.color = new Color(Dark.r, Dark.g, Dark.b, solid ? 1f : .8f);
            foreach (MenuRow old in _rows)
            {
                old.gameObject.SetActive(false);
                Destroy(old.gameObject);
            }

            _rows.Clear();
            _column.sizeDelta = new Vector2(Wide, TitleHeight + items.Count * RowHeight);
            for (int i = 0; i < items.Count; i++) _rows.Add(Row(items[i], TitleHeight + i * RowHeight));
            for (int i = 0; i < _rows.Count; i++)
            {
                _rows[i].navigation = new Navigation
                {
                    mode = Navigation.Mode.Explicit,
                    selectOnUp = _rows[(i + _rows.Count - 1) % _rows.Count],
                    selectOnDown = _rows[(i + 1) % _rows.Count]
                };
            }

            _canvas.enabled = true;
            Refresh();
            _rows[selected].Select();
        }

        public void Close()
        {
            _canvas.enabled = false;
            Back = null;
            EventSystem.current.SetSelectedGameObject(null);
        }

        /// <summary>After a change of language, text size or value.</summary>
        public void Refresh()
        {
            _title.text = _name;
            _corner.fontSize = Letters * 3 / 4 * TextSize / 100;
            foreach (MenuRow row in _rows) row.Refresh(Letters * TextSize / 100);
        }

        private MenuRow Row(MenuItem item, float down)
        {
            Image box = Box(item.Name, _column, Vector2.up, Vector2.one, Color.white);
            box.raycastTarget = true;
            Place(box.rectTransform, down, RowHeight - 4);
            var row = box.gameObject.AddComponent<MenuRow>();
            row.Menu = this;
            row.Item = item;
            row.targetGraphic = box;
            ColorBlock colours = row.colors;
            colours.normalColor = Color.clear;
            colours.highlightedColor = colours.selectedColor = colours.pressedColor = Lit;
            colours.fadeDuration = .05f;
            row.colors = colours;
            row.Mark = Write("Mark", box.transform, TextAnchor.MiddleLeft);
            row.Mark.text = "›";
            row.Mark.enabled = false;
            row.Mark.rectTransform.offsetMin = new Vector2(14, 0);
            row.Name = Write("Name", box.transform, item.Step == null ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft);
            if (item.Step == null) return row;
            row.Name.rectTransform.offsetMin = new Vector2(36, 0);
            row.Value = Write("Value", box.transform, TextAnchor.MiddleCenter);
            row.Value.rectTransform.anchorMin = new Vector2(.5f, 0);
            return row;
        }

        private static Image Box(string name, Transform parent, Vector2 least, Vector2 most, Color colour)
        {
            var box = new GameObject(name, typeof(RectTransform)).AddComponent<Image>();
            box.transform.SetParent(parent, false);
            Stretch(box.rectTransform, least, most);
            box.color = colour;
            return box;
        }

        private Label Write(string name, Transform parent, TextAnchor side)
        {
            var label = new GameObject(name, typeof(RectTransform)).AddComponent<Label>();
            label.transform.SetParent(parent, false);
            Stretch(label.rectTransform, Vector2.zero, Vector2.one);
            label.font = _font;
            label.color = Ink;
            label.alignment = side;
            label.raycastTarget = false;
            label.horizontalOverflow = HorizontalWrapMode.Overflow;
            label.verticalOverflow = VerticalWrapMode.Overflow;
            return label;
        }

        private static void Stretch(RectTransform rect, Vector2 least, Vector2 most)
        {
            rect.anchorMin = least;
            rect.anchorMax = most;
            rect.offsetMin = rect.offsetMax = Vector2.zero;
        }

        // From the top of the column, as wide as it is.
        private static void Place(RectTransform rect, float down, float height)
        {
            rect.anchorMin = Vector2.up;
            rect.anchorMax = Vector2.one;
            rect.pivot = new Vector2(.5f, 1);
            rect.anchoredPosition = new Vector2(0, -down);
            rect.sizeDelta = new Vector2(0, height);
        }
    }
}
