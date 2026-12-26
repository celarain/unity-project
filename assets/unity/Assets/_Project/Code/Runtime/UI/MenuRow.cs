using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;
using Label = UnityEngine.UI.Text;

namespace __NAME__.UI
{
    /// <summary>A line of a menu. Mouse, keyboard, stick and directional pad all do the same on it.</summary>
    public sealed class MenuRow : Selectable, ISubmitHandler, ICancelHandler, IPointerClickHandler
    {
        public MenuItem Item;
        public Menu Menu;
        public Label Name, Value, Mark;

        public void Refresh(int size)
        {
            Name.text = Item.Name;
            Name.fontSize = size;
            Mark.fontSize = size;
            if (Value == null) return;
            Value.text = "‹   " + Item.Value() + "   ›";
            Value.fontSize = size;
        }

        // The marker says which one it is without depending on the colour.
        public override void OnSelect(BaseEventData e) { base.OnSelect(e); Mark.enabled = true; }
        public override void OnDeselect(BaseEventData e) { base.OnDeselect(e); Mark.enabled = false; }
        public override void OnPointerEnter(PointerEventData e) { base.OnPointerEnter(e); Select(); }

        public override void OnMove(AxisEventData e)
        {
            if (Item.Step != null && e.moveDir == MoveDirection.Left) Do(-1);
            else if (Item.Step != null && e.moveDir == MoveDirection.Right) Do(1);
            else base.OnMove(e);
        }

        public void OnSubmit(BaseEventData e)
        {
            // Alt+Enter only changes between window and full screen.
            if (Keyboard.current == null || !Keyboard.current.altKey.isPressed) Do(1);
        }

        public void OnCancel(BaseEventData e) => Menu.Back?.Invoke();

        /// <summary>On a value, its left half goes back.</summary>
        public void OnPointerClick(PointerEventData e)
        {
            if (e.button != PointerEventData.InputButton.Left) return;
            bool back = Item.Step != null && RectTransformUtility.ScreenPointToLocalPointInRectangle(
                Value.rectTransform, e.position, e.pressEventCamera, out Vector2 at) && at.x < Value.rectTransform.rect.center.x;
            Do(back ? -1 : 1);
        }

        private void Do(int step)
        {
            Menu.Chosen?.Invoke();
            if (Item.Step == null) { Item.Press(); return; }
            Item.Step(step);
            Menu.Refresh();
        }
    }

    /// <summary>Something to press, or a value to change.</summary>
    public sealed class MenuItem
    {
        public readonly __NAME__.Text.Say Name;
        public readonly Action Press;
        public readonly Func<string> Value;
        public readonly Action<int> Step;

        public MenuItem(__NAME__.Text.Say name, Action press) { Name = name; Press = press; }
        public MenuItem(__NAME__.Text.Say name, Func<string> value, Action<int> step) { Name = name; Value = value; Step = step; }
    }
}
