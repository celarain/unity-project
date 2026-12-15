using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace __NS__.Tests
{
    public class LayoutTests
    {
        [Test]
        public void ScenesAndPipelineAreConfigured()
        {
            var scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
            CollectionAssert.AreEqual(new[] { "Assets/_Project/Scenes/Boot.unity", "Assets/_Project/Scenes/Match.unity" }, scenes.Take(2));
            Assert.IsTrue(scenes.All(File.Exists));
            Assert.IsNotNull(GraphicsSettings.defaultRenderPipeline);
        }

        [System.Serializable]
        private class Definition { public bool noEngineReferences = false; }

        [TestCase("Core"), TestCase("Sim"), TestCase("Bot"), TestCase("Net")]
        public void SimulationDoesNotDependOnUnity(string module)
        {
            var path = $"Assets/_Project/Code/Runtime/{module}/__NS__.{module}.asmdef";
            Assert.IsTrue(JsonUtility.FromJson<Definition>(File.ReadAllText(path)).noEngineReferences);
        }
    }
}
