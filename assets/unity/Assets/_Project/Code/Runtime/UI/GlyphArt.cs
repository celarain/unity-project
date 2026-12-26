using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using __NAME__.Interaction;
using __NAME__.Text;

namespace __NAME__.UI
{
    public enum Shape
    {
        Disc, Cross, Circle, Square, Triangle, Lines, Pages, Rays, Plus, Minus, Stick, PadUp, PadDown, PadLeft, PadRight,
        Cap, CapUp, CapDown, CapLeft, CapRight, MouseLeft, MouseRight, MouseMiddle, MouseBack, MouseForward
    }

    /// <summary>
    /// The drawings of keys and buttons, plain and our own. Each is worked out at the very size it is shown, so it is sharp on
    /// any screen. White, with what goes inside cut out of it. The letters are text on top.
    /// </summary>
    public static class GlyphArt
    {
        private static readonly Dictionary<(Shape, int, int), Sprite> Made = new Dictionary<(Shape, int, int), Sprite>();

        /// <summary>What it looks like and what is written on it. Buttons go by their place, whatever they are called.</summary>
        public static (Shape shape, string label) Of(Device device, int code)
        {
            if (code >= Controls.Pad) return Button(device, (GamepadButton)(code - Controls.Pad));
            if (code >= Controls.Mouse) return (Shape.MouseLeft + code - Controls.Mouse, "");
            switch ((Key)code)
            {
                case Key.None: return (Shape.Cap, "...");
                case Key.UpArrow: return (Shape.CapUp, "");
                case Key.DownArrow: return (Shape.CapDown, "");
                case Key.LeftArrow: return (Shape.CapLeft, "");
                case Key.RightArrow: return (Shape.CapRight, "");
                default: return (Shape.Cap, KeyName((Key)code));
            }
        }

        private static (Shape, string) Button(Device device, GamepadButton button)
        {
            bool nintendo = device == Device.Nintendo, shapes = device == Device.PlayStation, xbox = device == Device.Xbox;
            string By(string ofXbox, string ofNintendo, string rest) => xbox ? ofXbox : nintendo ? ofNintendo : rest;
            switch (button)
            {
                case GamepadButton.DpadUp: return (Shape.PadUp, "");
                case GamepadButton.DpadDown: return (Shape.PadDown, "");
                case GamepadButton.DpadLeft: return (Shape.PadLeft, "");
                case GamepadButton.DpadRight: return (Shape.PadRight, "");
                case GamepadButton.South: return shapes ? (Shape.Cross, "") : (Shape.Disc, nintendo ? "B" : "A");
                case GamepadButton.East: return shapes ? (Shape.Circle, "") : (Shape.Disc, nintendo ? "A" : "B");
                case GamepadButton.West: return shapes ? (Shape.Square, "") : (Shape.Disc, nintendo ? "Y" : "X");
                case GamepadButton.North: return shapes ? (Shape.Triangle, "") : (Shape.Disc, nintendo ? "X" : "Y");
                case GamepadButton.LeftShoulder: return (Shape.Cap, By("LB", "L", "L1"));
                case GamepadButton.RightShoulder: return (Shape.Cap, By("RB", "R", "R1"));
                case GamepadButton.LeftTrigger: return (Shape.Cap, By("LT", "ZL", "L2"));
                case GamepadButton.RightTrigger: return (Shape.Cap, By("RT", "ZR", "R2"));
                case GamepadButton.LeftStick: return (Shape.Stick, By("L", "L", "L3"));
                case GamepadButton.RightStick: return (Shape.Stick, By("R", "R", "R3"));
                case GamepadButton.Start: return (nintendo ? Shape.Plus : Shape.Lines, "");
                default: return (nintendo ? Shape.Minus : shapes ? Shape.Rays : Shape.Pages, "");
            }
        }

        /// <summary>As it is written on the player's own keyboard.</summary>
        private static string KeyName(Key key)
        {
            switch (key)
            {
                case Key.Space: return new Say("Espacio", "Space");
                case Key.Enter: return new Say("Intro", "Enter");
                case Key.Escape: return Say.Own("Esc");
                case Key.Tab: return Say.Own("Tab");
                case Key.Backspace: return new Say("Retroceso", "Backspace");
                case Key.LeftShift: return new Say("Mayús", "Shift");
                case Key.RightShift: return new Say("Mayús der.", "Right Shift");
                case Key.LeftCtrl: return Say.Own("Ctrl");
                case Key.RightCtrl: return new Say("Ctrl der.", "Right Ctrl");
                case Key.LeftAlt: return Say.Own("Alt");
                case Key.RightAlt: return new Say("Alt Gr", "Right Alt");
                case Key.Insert: return new Say("Insert", "Ins");
                case Key.Delete: return new Say("Supr", "Del");
                case Key.Home: return new Say("Inicio", "Home");
                case Key.End: return new Say("Fin", "End");
                case Key.PageUp: return new Say("Re Pág", "Page Up");
                case Key.PageDown: return new Say("Av Pág", "Page Down");
                case Key.CapsLock: return new Say("Bloq Mayús", "Caps Lock");
                case Key.NumLock: return new Say("Bloq Num", "Num Lock");
                case Key.ScrollLock: return new Say("Bloq Despl", "Scroll Lock");
                case Key.Pause: return new Say("Pausa", "Pause");
                case Key.NumpadEnter: return new Say("Num Intro", "Num Enter");
                case Key.NumpadPlus: return Say.Own("Num +");
                case Key.NumpadMinus: return Say.Own("Num -");
                case Key.NumpadMultiply: return Say.Own("Num *");
                case Key.NumpadDivide: return Say.Own("Num /");
                case Key.NumpadPeriod: return Say.Own("Num .");
            }

            if (key >= Key.Numpad0 && key <= Key.Numpad9) return "Num " + (key - Key.Numpad0);
            string written = Keyboard.current?[key].displayName;
            return string.IsNullOrWhiteSpace(written) ? key.ToString() : written.Length == 1 ? written.ToUpperInvariant() : written;
        }

        public static Sprite Draw(Shape shape, int width, int height)
        {
            if (Made.TryGetValue((shape, width, height), out Sprite sprite) && sprite != null) return sprite;
            var pixels = new Color32[width * height];
            float half = height / 2f;
            for (int i = 0; i < pixels.Length; i++)
            {
                // One is half the height, from the centre, and up is up.
                var at = new Vector2((i % width + .5f - width / 2f) / half, (i / width + .5f) / half - 1);
                byte solid = (byte)(255 * Mathf.Clamp01(.5f - Distance(shape, at, width / (float)height) * half));
                pixels[i] = new Color32(255, 255, 255, solid);
            }

            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            texture.SetPixels32(pixels);
            texture.Apply(false, true);
            sprite = Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(.5f, .5f), 100, 0, SpriteMeshType.FullRect);
            sprite.hideFlags = HideFlags.HideAndDontSave;
            return Made[(shape, width, height)] = sprite;
        }

        // How far a point is from the drawing, below zero inside.
        private static float Distance(Shape shape, Vector2 p, float wide)
        {
            const float line = .1f;
            Vector2 V(float x, float y) => new Vector2(x, y);
            float Cut(float body, float hole) => Mathf.Max(body, -hole);
            float Outline(float body) => Mathf.Abs(body + .08f) - .08f;
            float Path(params Vector2[] points)
            {
                float near = float.MaxValue;
                for (int i = 1; i < points.Length; i++) near = Mathf.Min(near, Line(p, points[i - 1], points[i]));
                return near - line;
            }

            if (shape >= Shape.MouseLeft)
            {
                float body = Box(p, V(.62f, .94f), .6f), outline = Outline(body);
                switch (shape)
                {
                    case Shape.MouseLeft: return Mathf.Min(outline, Mathf.Max(body, p.x + .06f, .06f - p.y));
                    case Shape.MouseRight: return Mathf.Min(outline, Mathf.Max(body, .06f - p.x, .06f - p.y));
                    case Shape.MouseMiddle: return Mathf.Min(outline, Line(p, V(0, .25f), V(0, .5f)) - .17f);
                    case Shape.MouseBack: return Mathf.Min(outline, Box(p - V(-.6f, -.22f), V(.24f, .2f), .06f));
                    default: return Mathf.Min(outline, Box(p - V(-.6f, .26f), V(.24f, .2f), .06f));
                }
            }

            if (shape >= Shape.Cap)
            {
                float cap = Box(p, V(wide - .04f, .92f), .3f);
                switch (shape)
                {
                    case Shape.CapUp: return Cut(cap, Arrow(p));
                    case Shape.CapDown: return Cut(cap, Arrow(-p));
                    case Shape.CapLeft: return Cut(cap, Arrow(V(p.y, -p.x)));
                    case Shape.CapRight: return Cut(cap, Arrow(V(p.y, p.x)));
                    default: return cap;
                }
            }

            if (shape >= Shape.PadUp)
            {
                float body = Mathf.Min(Box(p, V(.94f, .35f), .1f), Box(p, V(.35f, .94f), .1f));
                Vector2 arm = shape == Shape.PadUp ? V(0, .64f) : shape == Shape.PadDown ? V(0, -.64f) : shape == Shape.PadLeft ? V(-.64f, 0) : V(.64f, 0);
                return Mathf.Min(Outline(body), Box(p - arm, V(.33f, .33f), .08f));
            }

            float disc = p.magnitude - .95f;
            switch (shape)
            {
                case Shape.Stick: return Mathf.Min(Outline(disc), p.magnitude - .68f);
                case Shape.Cross: return Cut(disc, Mathf.Min(Path(V(-.38f, -.38f), V(.38f, .38f)), Path(V(-.38f, .38f), V(.38f, -.38f))));
                case Shape.Circle: return Cut(disc, Mathf.Abs(p.magnitude - .44f) - line);
                case Shape.Square: return Cut(disc, Path(V(-.38f, -.38f), V(-.38f, .38f), V(.38f, .38f), V(.38f, -.38f), V(-.38f, -.38f)));
                case Shape.Triangle: return Cut(disc, Path(V(-.46f, -.28f), V(0, .52f), V(.46f, -.28f), V(-.46f, -.28f)));
                case Shape.Lines: return Cut(disc, Mathf.Min(Path(V(-.42f, .34f), V(.42f, .34f)), Path(V(-.42f, 0), V(.42f, 0)), Path(V(-.42f, -.34f), V(.42f, -.34f))));
                case Shape.Rays: return Cut(disc, Mathf.Min(Path(V(-.26f, -.2f), V(-.48f, .22f)), Path(V(0, -.12f), V(0, .42f)), Path(V(.26f, -.2f), V(.48f, .22f))));
                case Shape.Plus: return Cut(disc, Mathf.Min(Path(V(-.46f, 0), V(.46f, 0)), Path(V(0, -.46f), V(0, .46f))));
                case Shape.Minus: return Cut(disc, Path(V(-.46f, 0), V(.46f, 0)));
                case Shape.Pages:
                    float front = Box(p - V(.14f, -.14f), V(.38f, .32f), .05f), back = Box(p - V(-.16f, .18f), V(.38f, .32f), .05f);
                    return Cut(disc, Mathf.Min(Outline(front), Cut(Outline(back), front - .1f)));
                default: return disc;
            }
        }

        private static float Box(Vector2 p, Vector2 half, float round)
        {
            var out1 = new Vector2(Mathf.Abs(p.x) - half.x + round, Mathf.Abs(p.y) - half.y + round);
            return Vector2.Max(out1, Vector2.zero).magnitude + Mathf.Min(Mathf.Max(out1.x, out1.y), 0) - round;
        }

        private static float Line(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 way = b - a;
            return (p - a - way * Mathf.Clamp01(Vector2.Dot(p - a, way) / way.sqrMagnitude)).magnitude;
        }

        // Pointing up.
        private static float Arrow(Vector2 p) => Mathf.Max(-.34f - p.y, Mathf.Abs(p.x) * .8f + p.y * .6f - .3f);
    }
}
