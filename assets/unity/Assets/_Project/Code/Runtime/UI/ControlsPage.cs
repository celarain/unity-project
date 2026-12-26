using System;
using System.Collections.Generic;
using UnityEngine;
using __NAME__.Core;
using __NAME__.Interaction;
using __NAME__.Text;

namespace __NAME__.UI
{
    /// <summary>
    /// The list of actions with their key and their button. Whatever a row is chosen with is what it changes: the keyboard
    /// or the mouse its key, and the controller its button.
    /// </summary>
    public static class ControlsPage
    {
        private const float Patience = 8;
        private static readonly string[] Drawings = { "", "A · LB", "× · L1", "B · L", "A · L1" };

        public static void Open(Menu menu, bool solid, Options options, Action<string> changed, Action back)
        {
            var rows = new List<MenuItem>();
            Act? waiting = null;
            bool pad = false;
            Func<string> note = Help;

            string Help() => new Say("Elige una acción y pulsa su tecla o su botón nuevo.", "Choose an action, then press its new key or button.");

            void Change(Act act)
            {
                // The menu answers before the frame has been looked at, and this press may be the first of its device.
                Controls.Tick();
                waiting = act;
                pad = Controls.Last >= Device.Xbox;
                note = () => pad
                    ? Say.It("Pulsa el botón nuevo para «{0}».", "Press the new button for “{0}”.", Name(act))
                    : Say.It("Pulsa la tecla nueva para «{0}».", "Press the new key for “{0}”.", Name(act));
                float until = Time.unscaledTime + Patience;
                menu.Listen(() =>
                {
                    int code = 0;
                    bool leave = Controls.PausePressed || Time.unscaledTime > until;
                    if (!leave && !Controls.Take(pad, out code)) return false;
                    Act? other = leave ? null : Controls.Bind(act, code);
                    if (!leave) changed(Options.Buttons);
                    note = other == null ? Help : (Func<string>)(() => Say.It("Ya se usaba para «{0}», así que se han intercambiado.",
                        "It was already used for “{0}”, so they have been swapped.", Name(other.Value)));
                    waiting = null;
                    return true;
                });
            }

            for (int i = 0; i < Controls.Table.Length; i++)
            {
                var act = (Act)i;
                rows.Add(new MenuItem(Controls.Table[i].name, ofPad => waiting == act && ofPad == pad ? 0 : Controls.Code(act, ofPad), () => Change(act)));
            }

            rows.Add(new MenuItem(new Say("Botones del mando", "Controller buttons"),
                () => options[Options.Buttons] == 0 ? new Say("Automático", "Automatic").ToString() : Drawings[options[Options.Buttons]],
                by =>
                {
                    options[Options.Buttons] = (options[Options.Buttons] + by + Drawings.Length) % Drawings.Length;
                    changed(Options.Buttons);
                }));
            rows.Add(new MenuItem(new Say("Valores de fábrica", "Restore defaults"), () =>
            {
                Controls.Reset();
                changed(Options.Buttons);
                note = () => new Say("Todo vuelve a estar como al principio.", "Everything is back as it was at first.");
                menu.Refresh();
            }));
            rows.Add(new MenuItem(new Say("Volver", "Back"), back));
            menu.Open(new Say("Controles", "Controls"), solid, rows, back, note: () => note());
        }

        private static string Name(Act act) => Controls.Table[(int)act].name;
    }
}
