using UnityEngine;

namespace __NAME__.Audio
{
    /// <summary>Music and effects, each as loud as the options say. All the sound of the game goes through here.</summary>
    public static class Sound
    {
        private static AudioSource _music, _effects;
        private static AudioClip _tick;

        public static void Play(AudioClip clip) => Source(ref _effects).PlayOneShot(clip);

        public static void Music(AudioClip clip)
        {
            Source(ref _music).clip = clip;
            _music.loop = true;
            _music.Play();
        }

        /// <summary>From 0 to 100.</summary>
        public static void Levels(int all, int music, int effects)
        {
            AudioListener.volume = Gain(all);
            Source(ref _music).volume = Gain(music);
            Source(ref _effects).volume = Gain(effects);
        }

        /// <summary>A plain click for the menus, until the game has its own.</summary>
        public static void Tick()
        {
            if (_tick == null)
            {
                const int rate = 44100;
                var wave = new float[rate / 25];
                for (int i = 0; i < wave.Length; i++)
                    wave[i] = .25f * Mathf.Sin(i * 2f * Mathf.PI * 660f / rate) * Mathf.Exp(-i * 180f / rate);
                _tick = AudioClip.Create("Tick", wave.Length, 1, rate, false);
                _tick.SetData(wave, 0);
            }

            Play(_tick);
        }

        // The ear hears half as loud well below half the volume.
        private static float Gain(int level) => level * level / 10000f;

        private static AudioSource Source(ref AudioSource source)
        {
            if (source != null) return source;
            var holder = new GameObject("Sound");
            Object.DontDestroyOnLoad(holder);
            source = holder.AddComponent<AudioSource>();
            source.playOnAwake = false;
            return source;
        }
    }
}
