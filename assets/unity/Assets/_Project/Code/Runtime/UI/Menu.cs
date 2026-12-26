using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;
using __NAME__.Interaction;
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
        private const int Wide = 760, RowHeight = 46, TitleHeight = 96, NoteHeight = 56, Letters = 24;
        public static readonly Color Ink = new Color(.93f, .94f, .95f), Dark = new Color(.07f, .08f, .1f),
            Lit = new Color(.24f, .3f, .38f);

        private readonly List<MenuRow> _rows = new List<MenuRow>();
        private Canvas _canvas;
        private Image _back;
        private RectTransform _column;
        private Label _title, _corner, _under;
        private Say _name;
        private Func<string> _note;
        private float _scale;

        /// <summary>What the back button does here. Null when there is nowhere to go back to.</summary>
        public Action Back { get; private set; }
        /// <summary>Told when a row is used, for its sound.</summary>
        public Action Chosen;
        /// <summary>In per cent.</summary>
        public int TextSize = 100;
        public bool IsOpen => _canvas.enabled;
        /// <summary>Waiting for a key, and then nothing else answers.</summary>
        public bool IsListening { get; private set; }
        public Hints Hints { get; private set; }

        public static Menu Create(Transform parent) => Screen("Menu", parent, 100).gameObject.AddComponent<Menu>();

        /// <summary>A layer over the game that grows with the screen.</summary>
        public static Canvas Screen(string name, Transform parent, int order)
        {
            var canvas = new GameObject(name, typeof(Canvas), typeof(CanvasScaler)).GetComponent<Canvas>();
            canvas.transform.SetParent(parent, false);
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = order;
            canvas.pixelPerfect = true;
            var scaler = canvas.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1280, 800);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
            return canvas;
        }

        private void Awake()
        {
            _canvas = GetComponent<Canvas>();
            _canvas.enabled = false;
            gameObject.AddComponent<GraphicRaycaster>();
            Hints = Hints.Create(transform.parent);
            Controls.Changed += Refresh;

            _back = Box("Back", transform, Vector2.zero, Vector2.one, Dark);
            _column = new GameObject("Column", typeof(RectTransform)).GetComponent<RectTransform>();
            _column.SetParent(transform, false);
            _title = Write("Title", _column, TextAnchor.MiddleCenter);
            Place(_title.rectTransform, 0, TitleHeight);
            _title.fontSize = 48;
            _under = Write("Note", _column, TextAnchor.MiddleCenter);
            Place(_under.rectTransform, TitleHeight, NoteHeight - 8);
            _under.horizontalOverflow = HorizontalWrapMode.Wrap;
            _corner = Write("Corner", transform, TextAnchor.LowerRight);
            _corner.rectTransform.offsetMin = _corner.rectTransform.offsetMax = new Vector2(-24, 16);

            var events = new GameObject("Events", typeof(EventSystem), typeof(InputSystemUIInputModule));
            events.transform.SetParent(transform, false);
            var input = events.GetComponent<InputSystemUIInputModule>();
            input.AssignDefaultActions();
            input.deselectOnBackgroundClick = false;
            // Unity takes the button with an A on it, and on some controllers that is the one on the right.
            var asset = ScriptableObject.CreateInstance<InputActionAsset>();
            InputActionMap map = asset.AddActionMap("Menu");
            // Both before giving them: once one is in use, the list is closed.
            InputActionReference accept = Fixed(map, "Accept", "<Keyboard>/enter", "<Keyboard>/numpadEnter", "<Gamepad>/buttonSouth"),
                back = Fixed(map, "Back", "<Keyboard>/escape", "<Gamepad>/buttonEast");
            input.submit = accept;
            input.cancel = back;
        }

        private static InputActionReference Fixed(InputActionMap map, string name, params string[] keys)
        {
            InputAction action = map.AddAction(name, InputActionType.Button);
            foreach (string key in keys) action.AddBinding(key);
            return InputActionReference.Create(action);
        }

        private void OnDestroy() => Controls.Changed -= Refresh;

        private void LateUpdate()
        {
            if (_scale != _canvas.scaleFactor) Refresh();
        }

        /// <param name="solid">Hides what is behind. A pause lets it show through.</param>
        /// <param name="selected">The row to start on, so going back returns to where the player was.</param>
        /// <param name="corner">Small, at the bottom right. For the version.</param>
        /// <param name="note">What the player has to know here, under the title.</param>
        public void Open(Say title, bool solid, IReadOnlyList<MenuItem> items, Action back, int selected = 0, string corner = "",
            Func<string> note = null)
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
            _note = note;
            int top = TitleHeight + (note == null ? 0 : NoteHeight);
            _column.sizeDelta = new Vector2(Wide, top + items.Count * RowHeight);
            for (int i = 0; i < items.Count; i++) _rows.Add(Row(items[i], top + i * RowHeight));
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
            ShowHints();
            _rows[selected].Select();
        }

        /// <summary>Until it says that it is done, the menu answers to nothing.</summary>
        public void Listen(Func<bool> done) => StartCoroutine(Listening(done));

        private IEnumerator Listening(Func<bool> done)
        {
            Quiet(true);
            do yield return null; while (!done());
            Refresh();
            // The same press must not choose a row as well.
            yield return null;
            Quiet(false);
        }

        private void Quiet(bool quiet)
        {
            IsListening = quiet;
            EventSystem.current.sendNavigationEvents = !quiet;
            GetComponent<GraphicRaycaster>().enabled = !quiet;
            Refresh();
            ShowHints();
        }

        private void ShowHints()
        {
            if (IsListening) Hints.Show((Controls.Pause, new Say("Cancelar", "Cancel")));
            else if (Back == null) Hints.Show((Controls.Accept, new Say("Aceptar", "Accept")));
            else Hints.Show((Controls.Accept, new Say("Aceptar", "Accept")), (Controls.Back, new Say("Volver", "Back")));
        }

        public void Close()
        {
            _canvas.enabled = false;
            Back = null;
            Hints.Show();
            EventSystem.current.SetSelectedGameObject(null);
        }

        /// <summary>After a change of language, text size, value, device or screen.</summary>
        public void Refresh()
        {
            _scale = _canvas.scaleFactor;
            Hints.TextSize = TextSize;
            Hints.Refresh();
            _title.text = _name;
            _corner.fontSize = Letters * 3 / 4 * TextSize / 100;
            _under.text = _note == null ? "" : _note();
            _under.fontSize = Letters * 5 / 6 * TextSize / 100;
            foreach (MenuRow row in _rows) row.Refresh(Letters * TextSize / 100, _scale);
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
            // Only the selected one, so a mouse left lying on another does not light it.
            colours.normalColor = colours.highlightedColor = Color.clear;
            colours.selectedColor = colours.pressedColor = Lit;
            colours.fadeDuration = .05f;
            row.colors = colours;
            row.Mark = Write("Mark", box.transform, TextAnchor.MiddleLeft);
            row.Mark.text = "›";
            row.Mark.enabled = false;
            row.Mark.rectTransform.offsetMin = new Vector2(14, 0);
            row.Name = Write("Name", box.transform, item.Press != null && item.Code == null ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft);
            if (item.Step == null && item.Code == null) return row;
            row.Name.rectTransform.offsetMin = new Vector2(36, 0);
            if (item.Code != null)
            {
                row.Key = Glyph.Create(box.transform);
                row.Key.Rect.anchorMin = row.Key.Rect.anchorMax = new Vector2(.62f, .5f);
                row.Button = Glyph.Create(box.transform);
                row.Button.Rect.anchorMin = row.Button.Rect.anchorMax = new Vector2(.87f, .5f);
                return row;
            }

            row.Value = Write("Value", box.transform, TextAnchor.MiddleCenter);
            row.Value.rectTransform.anchorMin = new Vector2(.5f, 0);
            return row;
        }

        public static Image Box(string name, Transform parent, Vector2 least, Vector2 most, Color colour)
        {
            var box = new GameObject(name, typeof(RectTransform)).AddComponent<Image>();
            box.transform.SetParent(parent, false);
            Stretch(box.rectTransform, least, most);
            box.color = colour;
            return box;
        }

        public static Label Write(string name, Transform parent, TextAnchor side)
        {
            var label = new GameObject(name, typeof(RectTransform)).AddComponent<Label>();
            label.transform.SetParent(parent, false);
            Stretch(label.rectTransform, Vector2.zero, Vector2.one);
            label.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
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
