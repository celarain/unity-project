using System.IO;
using System.Text;

namespace __NAME__.Core
{
    public static class SafeFile
    {
        /// <summary>Written beside the old one and then swapped, so a cut halfway leaves a good file.</summary>
        /// <param name="old">Where the one it replaces is kept. Without it, it goes.</param>
        public static void Write(string path, string text, string old = null)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path)));
            string fresh = path + ".new";
            using (var file = new FileStream(fresh, FileMode.Create))
            {
                byte[] bytes = Encoding.UTF8.GetBytes(text);
                file.Write(bytes, 0, bytes.Length);
                file.Flush(true);       // really on the disk before the swap, in case the power goes
            }

            if (File.Exists(path)) File.Replace(fresh, path, old);
            else File.Move(fresh, path);
        }
    }
}
