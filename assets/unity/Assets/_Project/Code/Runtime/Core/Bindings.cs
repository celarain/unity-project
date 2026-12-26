using System;

namespace __NAME__.Core
{
    /// <summary>
    /// Which key does each action, or which button. They are numbers here, and 0 is none. Every action always has one, and
    /// two never share it, whatever the options file says.
    /// </summary>
    public sealed class Bindings
    {
        private readonly int[] _normal, _now;

        public Bindings(params int[] normal)
        {
            _normal = normal;
            _now = (int[])normal.Clone();
        }

        public int this[int action] => _now[action];
        public bool IsNormal(int action) => _now[action] == _normal[action];
        public void Reset() => _normal.CopyTo(_now, 0);

        /// <summary>What the player chose wins. An action whose default was taken gets one that is left over.</summary>
        public void Load(Func<int, int> chosen)
        {
            Array.Clear(_now, 0, _now.Length);
            for (int i = 0; i < _now.Length; i++) Give(i, chosen(i));
            for (int i = 0; i < _now.Length; i++) Give(i, _normal[i]);
            for (int i = 0; i < _now.Length; i++) Give(i, Array.Find(_normal, IsFree));
        }

        /// <summary>If another action had it, they swap. Tells which one, or -1.</summary>
        public int Bind(int action, int code)
        {
            int other = Array.IndexOf(_now, code);
            if (other == action) return -1;
            if (other >= 0) _now[other] = _now[action];
            _now[action] = code;
            return other;
        }

        private bool IsFree(int code) => Array.IndexOf(_now, code) < 0;

        private void Give(int action, int code)
        {
            if (_now[action] == 0 && IsFree(code)) _now[action] = code;
        }
    }
}
