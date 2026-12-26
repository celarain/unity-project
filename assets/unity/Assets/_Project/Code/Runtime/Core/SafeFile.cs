using System.IO;

namespace __NAME__.Core
{
    public static class SafeFile
    {
        /// <summary>Written beside the old one and then swapped, so a cut halfway leaves a good file.</summary>
        public static void Write(string path, string text)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path)));
            string fresh = path + ".new";
            File.WriteAllText(fresh, text);
            if (File.Exists(path)) File.Replace(fresh, path, null);
            else File.Move(fresh, path);
        }
    }
}
