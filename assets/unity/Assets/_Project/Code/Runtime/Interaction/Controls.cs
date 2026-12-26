using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.InputSystem.DualShock;
using UnityEngine.InputSystem.LowLevel;
using __NAME__.Core;
using __NAME__.Text;

namespace __NAME__.Interaction
{
    /// <summary>What the player can do, in the order of the list in the options. Each one has its line in Controls.Table.</summary>
    public enum Act { Up, Down, Left, Right, Use, Other }

    /// <summary>Whose buttons to draw.</summary>
    public enum Device { Keys, Mouse, Xbox, PlayStation, Nintendo, SteamDeck }

    /// <summary>The same thing on each device, as codes of Controls.</summary>
    public readonly struct Press
    {
        private readonly int _key, _mouse, _button;
        public Press(int key, int mouse, int button) { _key = key; _mouse = mouse; _button = button; }
        public int On(Device device) => device >= Device.Xbox ? _button : device == Device.Mouse ? _mouse : _key;
    }

    /// <summary>
    /// Keyboard, mouse and controller. The game asks for actions, Controls.Pressed(Act.Use), and never for a key.
    /// Buttons go by where they are, so the bottom one is the same on every controller whatever is written on it. The left
    /// stick always moves. Accept, back and pause are fixed: nobody can be left without them.
    /// A key is its number in Key, and mouse and controller buttons start at Mouse and Pad.
    /// </summary>
    public static class Controls
    {
        public const int Mouse = 200, Pad = 300;

        public static readonly (Say name, int key, int button)[] Table =
        {
            (new Say("Arriba", "Up"), (int)Key.W, Pad + (int)GamepadButton.DpadUp),
            (new Say("Abajo", "Down"), (int)Key.S, Pad + (int)GamepadButton.DpadDown),
            (new Say("Izquierda", "Left"), (int)Key.A, Pad + (int)GamepadButton.DpadLeft),
            (new Say("Derecha", "Right"), (int)Key.D, Pad + (int)GamepadButton.DpadRight),
            (new Say("Acción", "Action"), (int)Key.Space, Pad + (int)GamepadButton.South),
            (new Say("Segunda acción", "Second action"), (int)Key.E, Pad + (int)GamepadButton.West),
        };

        public static readonly Press
            Accept = new Press((int)Key.Enter, Mouse, Pad + (int)GamepadButton.South),
            Back = new Press((int)Key.Escape, (int)Key.Escape, Pad + (int)GamepadButton.East),
            Pause = new Press((int)Key.Escape, (int)Key.Escape, Pad + (int)GamepadButton.Start);

        private static readonly GamepadButton[] Buttons =
        {
            GamepadButton.DpadUp, GamepadButton.DpadDown, GamepadButton.DpadLeft, GamepadButton.DpadRight, GamepadButton.North,
            GamepadButton.East, GamepadButton.South, GamepadButton.West, GamepadButton.LeftStick, GamepadButton.RightStick,
            GamepadButton.LeftShoulder, GamepadButton.RightShoulder, GamepadButton.LeftTrigger, GamepadButton.RightTrigger,
            GamepadButton.Start, GamepadButton.Select
        };

        private static readonly Bindings Keys = new Bindings(Array.ConvertAll(Table, t => t.key)),
            Pads = new Bindings(Array.ConvertAll(Table, t => t.button));

        private static Options _options = new Options();
        private static Device _last;        // Xbox stands for any controller
        private static Gamepad _pad;
        private static bool _deck;

        /// <summary>False with a menu open, and then no action answers.</summary>
        public static bool Playing;
        /// <summary>Another device was touched, or a key was changed.</summary>
        public static event Action Changed;

        /// <summary>The last one touched.</summary>
        public static Device Last => _last == Device.Xbox ? PadKind : _last;

        /// <summary>Under Steam every controller may look the same, so the option wins over what it says it is.</summary>
        public static Device PadKind
        {
            get
            {
                int chosen = _options[Options.Buttons];
                if (chosen > 0) return Device.Xbox + chosen - 1;
                Gamepad pad = Current;
                if (pad is DualShockGamepad) return Device.PlayStation;
                if (pad != null && (pad.layout.Contains("Switch") || pad.description.manufacturer?.Contains("Nintendo") == true))
                    return Device.Nintendo;
                return _deck ? Device.SteamDeck : Device.Xbox;
            }
        }

        private static Gamepad Current => _pad != null && _pad.added ? _pad : Gamepad.current;

        public static bool Held(Act act) => Playing && (Find(Keys[(int)act])?.isPressed == true || Find(Pads[(int)act])?.isPressed == true);

        public static bool Pressed(Act act) =>
            Playing && (Find(Keys[(int)act])?.wasPressedThisFrame == true || Find(Pads[(int)act])?.wasPressedThisFrame == true);

        /// <summary>One long at most, with the stick or with the four directions.</summary>
        public static Vector2 Move
        {
            get
            {
                if (!Playing) return Vector2.zero;
                float Way(Act act) => Held(act) ? 1 : 0;
                var move = new Vector2(Way(Act.Right) - Way(Act.Left), Way(Act.Up) - Way(Act.Down));
                return Vector2.ClampMagnitude(Current != null ? move + Current.leftStick.ReadValue() : move, 1);
            }
        }

        /// <summary>To say on the screen how an action is done.</summary>
        public static Press Of(Act act) => new Press(Code(act, false), Code(act, false), Code(act, true));
        public static int Code(Act act, bool pad) => (pad ? Pads : Keys)[(int)act];

        public static void Load(Options options, bool deck)
        {
            _options = options;
            _deck = deck;
            _last = deck ? Device.Xbox : Device.Keys;
            foreach (bool pad in new[] { false, true })
            {
                for (int i = 0; i < Table.Length; i++) options.Add(Name(i, pad), 0, 0, 999);
                (pad ? Pads : Keys).Load(i => MayUse(options[Name(i, pad)], pad) ? options[Name(i, pad)] : 0);
            }
        }

        /// <summary>If another action had it, they swap, and it tells which one.</summary>
        public static Act? Bind(Act act, int code)
        {
            bool pad = code >= Pad;
            int other = (pad ? Pads : Keys).Bind((int)act, code);
            Keep(pad);
            return other < 0 ? (Act?)null : (Act)other;
        }

        public static void Reset()
        {
            Keys.Reset();
            Pads.Reset();
            Keep(false);
            Keep(true);
        }

        /// <summary>Every frame, before anybody asks.</summary>
        public static void Tick()
        {
            foreach (Gamepad pad in Gamepad.all)
            {
                if (!IsTouched(pad)) continue;
                Touch(Device.Xbox, pad);
                return;
            }

            var mouse = UnityEngine.InputSystem.Mouse.current;
            if (Keyboard.current != null && Keyboard.current.anyKey.wasPressedThisFrame) Touch(Device.Keys, _pad);
            else if (mouse != null && (mouse.delta.ReadValue().sqrMagnitude > 4 || mouse.leftButton.wasPressedThisFrame)) Touch(Device.Mouse, _pad);
            else if (_last == Device.Xbox && !_deck && Gamepad.all.Count == 0) Touch(Device.Keys, null);
        }

        /// <summary>The key, mouse button or controller button pressed in this frame, if an action can use it.</summary>
        public static bool Take(bool pad, out int code)
        {
            for (code = pad ? Pad : 1; code < (pad ? Pad + 40 : Mouse + 5); code++)
            {
                if (MayUse(code, pad) && Find(code)?.wasPressedThisFrame == true) return true;
            }

            return false;
        }

        public static bool PausePressed => Find(Pause.On(Device.Keys))?.wasPressedThisFrame == true || Find(Pause.On(Device.Xbox))?.wasPressedThisFrame == true;

        // Not the fixed ones, nor those that belong to the system.
        public static bool MayUse(int code, bool pad)
        {
            if (pad) return code != Pad + (int)GamepadButton.Start && Array.IndexOf(Buttons, (GamepadButton)(code - Pad)) >= 0;
            if (code >= Mouse) return code < Mouse + 5;
            var key = (Key)code;
            return code > 0 && Enum.IsDefined(typeof(Key), key) && key != Key.Escape && key != Key.LeftMeta && key != Key.RightMeta &&
                key != Key.ContextMenu && key != Key.PrintScreen && code != 111;       // 111 is no key: it tells that a text is being composed
        }

        private static ButtonControl Find(int code)
        {
            if (code >= Pad) return Current?[(GamepadButton)(code - Pad)];
            if (code < Mouse) return Keyboard.current?[(Key)code];
            var mouse = UnityEngine.InputSystem.Mouse.current;
            if (mouse == null) return null;
            switch (code - Mouse)
            {
                case 0: return mouse.leftButton;
                case 1: return mouse.rightButton;
                case 2: return mouse.middleButton;
                case 3: return mouse.backButton;
                default: return mouse.forwardButton;
            }
        }

        // A stick at rest is never quite still.
        private static bool IsTouched(Gamepad pad)
        {
            foreach (GamepadButton button in Buttons)
            {
                if (pad[button].wasPressedThisFrame) return true;
            }

            return pad.leftStick.ReadValue().sqrMagnitude > .25f || pad.rightStick.ReadValue().sqrMagnitude > .25f;
        }

        private static void Touch(Device device, Gamepad pad)
        {
            if (_last == device && _pad == pad) return;
            _last = device;
            _pad = pad;
            Changed?.Invoke();
        }

        // Only what is not the default, as with every option.
        private static void Keep(bool pad)
        {
            Bindings all = pad ? Pads : Keys;
            for (int i = 0; i < Table.Length; i++)
            {
                if (all.IsNormal(i)) _options.Forget(Name(i, pad));
                else _options[Name(i, pad)] = all[i];
            }

            Changed?.Invoke();
        }

        private static string Name(int act, bool pad) => (pad ? "pad_" : "key_") + ((Act)act).ToString().ToLowerInvariant();
    }
}
