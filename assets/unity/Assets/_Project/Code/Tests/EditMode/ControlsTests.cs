using System;
using System.Linq;
using NUnit.Framework;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using __NAME__.Core;
using __NAME__.Interaction;
using __NAME__.UI;

namespace __NAME__.Tests
{
    public class ControlsTests
    {
        [TearDown] public void Restore() => Controls.Load(Options.Now, false);

        [Test]
        public void TwoActionsNeverShareAKey()
        {
            var keys = new Bindings(10, 20, 30);
            Assert.AreEqual(-1, keys.Bind(0, 40));
            Assert.AreEqual(-1, keys.Bind(0, 40), "the one it had");
            Assert.AreEqual(1, keys.Bind(0, 20));
            Assert.AreEqual((20, 40, 30), (keys[0], keys[1], keys[2]));
            keys.Reset();
            Assert.AreEqual((10, 20, 30), (keys[0], keys[1], keys[2]));

            // The third took the default of the first, and the second says the same as the third.
            keys.Load(i => i == 0 ? 0 : 10);
            Assert.AreEqual((20, 10, 30), (keys[0], keys[1], keys[2]));
        }

        [Test]
        public void TheyAreKeptWithTheOptions()
        {
            var options = new Options();
            Controls.Load(options, false);
            Assert.AreEqual("", options.Write());
            Assert.AreEqual(Act.Other, Controls.Bind(Act.Use, (int)Key.E));
            Controls.Bind(Act.Use, Controls.Pad + (int)GamepadButton.RightTrigger);
            string file = options.Write();
            Controls.Reset();
            Assert.AreEqual("", options.Write());

            var again = new Options();
            again.Read(file);
            Controls.Load(again, false);
            Assert.AreEqual(((int)Key.E, (int)Key.Space, Controls.Pad + (int)GamepadButton.RightTrigger),
                (Controls.Code(Act.Use, false), Controls.Code(Act.Other, false), Controls.Code(Act.Use, true)));
        }

        [Test]
        public void TheFixedOnesCannotBeTaken()
        {
            Assert.IsFalse(Controls.MayUse((int)Key.Escape, false));
            Assert.IsFalse(Controls.MayUse(Controls.Pad + (int)GamepadButton.Start, true));
            var options = new Options();
            options.Read("key_use=" + (int)Key.Escape + "\npad_use=" + (Controls.Pad + (int)GamepadButton.Start) + "\nkey_other=150");
            Controls.Load(options, false);
            foreach (Act act in Enum.GetValues(typeof(Act)))
                Assert.AreEqual((Controls.Table[(int)act].key, Controls.Table[(int)act].button), (Controls.Code(act, false), Controls.Code(act, true)));
        }

        /// <summary>By their place: the bottom one is A, a cross and B.</summary>
        [Test]
        public void EveryButtonHasItsOwnDrawing()
        {
            int[] codes = Enum.GetValues(typeof(GamepadButton)).Cast<int>().Distinct().Select(b => Controls.Pad + b).ToArray();
            foreach (Device device in new[] { Device.Xbox, Device.PlayStation, Device.Nintendo, Device.SteamDeck })
                Assert.AreEqual(16, codes.Select(c => GlyphArt.Of(device, c)).Distinct().Count(), device.ToString());
            int south = Controls.Accept.On(Device.Xbox);
            Assert.AreEqual(("A", Shape.Cross, "B", "A"), (GlyphArt.Of(Device.Xbox, south).label, GlyphArt.Of(Device.PlayStation, south).shape,
                GlyphArt.Of(Device.Nintendo, south).label, GlyphArt.Of(Device.SteamDeck, south).label));
        }
    }
}
